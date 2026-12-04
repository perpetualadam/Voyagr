"""Coverage declarations cannot manufacture routing authority."""
import copy

import pytest

from prototypes.graphhopper11.coverage_evidence import (
    InvalidCoverageEvidence, assess_coverage_evidence, normalize_coverage_evidence,
)


def sample():
    return dict(schema=1, graph_version='a'*64, source_version='b'*64,
                policy_version='c'*64, scope_sha256='d'*64,
                observed_at_epoch=100, valid_until_epoch=200, categories=[dict(
                    category='speed_cameras', coverage='DECLARED_COMPLETE', unresolved_count=0,
                    associations=[dict(evidence_sha256='e'*64, directed_edge_keys=[3, 2])])])


def assess(value, **changes):
    context = dict(expected_versions={key: sample()[key] for key in
                   ('graph_version', 'source_version', 'policy_version')},
                   expected_scope_sha256='d'*64, now_epoch=150)
    context.update(changes)
    return assess_coverage_evidence(value, **context)


def test_declarations_never_grant_authority_and_do_not_mutate_input():
    value = sample()
    before = copy.deepcopy(value)
    result = assess(value)
    assert result['binding_and_declared_time_match']
    assert result['coverage_verification'] == result['issuer_trust'] == 'UNVERIFIED'
    assert not any(result[key] for key in ('route_preview_allowed', 'navigation_allowed', 'automatic_selection_allowed'))
    result['evidence']['categories'].clear()
    assert value == before


@pytest.mark.parametrize('field', ['graph_version', 'source_version', 'policy_version', 'scope_sha256'])
def test_rebuilt_or_changed_evidence_cannot_reuse_binding(field):
    value = sample()
    value[field] = 'f'*64
    assert assess(value)['reasons'] == [field.replace('_sha256', '') + '_mismatch']


@pytest.mark.parametrize('now', [99, 200, 201])
def test_expired_or_future_evidence(now):
    assert assess(sample(), now_epoch=now)['reasons'] == ['outside_declared_validity']


def test_canonical_fingerprint_and_direction_preserved():
    value = sample()
    reordered = copy.deepcopy(value)
    reordered['categories'][0]['associations'][0]['directed_edge_keys'].reverse()
    assert assess(value)['fingerprint'] == assess(reordered)['fingerprint']
    reordered['categories'][0]['associations'][0]['directed_edge_keys'] = [2]
    assert assess(value)['fingerprint'] != assess(reordered)['fingerprint']


@pytest.mark.parametrize('mutation', [
    lambda v: v.update(navigation_allowed=True),
    lambda v: v.update(schema=True),
    lambda v: v.update(observed_at_epoch=True),
    lambda v: v.update(valid_until_epoch=100),
    lambda v: v['categories'].append(copy.deepcopy(v['categories'][0])),
    lambda v: v['categories'][0].update(unresolved_count=1),
    lambda v: v['categories'][0].update(category='made_up'),
    lambda v: v['categories'][0]['associations'][0].update(directed_edge_keys=[True]),
    lambda v: v['categories'][0]['associations'][0].update(directed_edge_keys=[2, 2]),
    lambda v: v['categories'][0]['associations'][0].update(directed_edge_keys=[]),
])
def test_invalid_or_contradictory_envelopes_refuse(mutation):
    value = sample()
    mutation(value)
    with pytest.raises(InvalidCoverageEvidence):
        normalize_coverage_evidence(value)


def test_empty_list_is_not_absence_or_authority():
    value = sample()
    value['categories'] = []
    assert assess(value)['coverage_verification'] == 'UNVERIFIED'
    assert not assess(value)['route_preview_allowed']


@pytest.mark.parametrize('context', [
    {'expected_versions': {}},
    {'expected_versions': dict(graph_version=None, source_version='b'*64, policy_version='c'*64)},
    {'expected_scope_sha256': 'not-a-digest'},
    {'now_epoch': True},
    {'now_epoch': -1},
])
def test_invalid_external_context_refuses(context):
    with pytest.raises(InvalidCoverageEvidence, match='coverage_context'):
        assess(sample(), **context)


def test_unresolved_and_incomplete_observations_are_retained():
    value = sample()
    value['categories'][0].update(coverage='INCOMPLETE', unresolved_count=4)
    result = assess(value)
    assert result['evidence']['categories'][0]['unresolved_count'] == 4
    assert not result['route_preview_allowed']
