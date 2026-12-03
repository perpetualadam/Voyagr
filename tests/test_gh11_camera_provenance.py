"""Fresh native evidence, rather than self-declared artifacts, anchors provenance."""
import copy
import hashlib
import json

import pytest

from prototypes.graphhopper11 import camera_provenance as provenance
from prototypes.graphhopper11.surface_policy import SurfaceRefused
from test_gh11_camera_association import native_camera  # noqa: F401


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def test_fake_bridge_cannot_publish_provenance():
    with pytest.raises(SurfaceRefused, match='primed_bridge_required'):
        provenance.build_camera_provenance(object())


@pytest.mark.parametrize('expected', [None, True, '', 'x'*64])
def test_invalid_pinned_identity_refuses_before_bridge(expected):
    with pytest.raises(SurfaceRefused, match='provenance_contract'):
        provenance.revalidate_camera_provenance(object(), {}, expected_sha256=expected)


def test_native_roundtrip_retains_unresolved_and_opposite_direction(native_camera):
    bridge, _, _, _ = native_camera
    artifact = provenance.build_camera_provenance(bridge)
    serialized = json.loads(json.dumps(artifact))
    result = provenance.revalidate_camera_provenance(bridge, serialized, expected_sha256=digest(artifact))
    rows = result['association_report']['observations']
    assert set(rows[1]['candidate_directed_edge_keys']) == {key ^ 1 for key in rows[0]['candidate_directed_edge_keys']}
    assert rows[-1]['status'] == 'UNVERIFIED'
    assert result['coverage'] == result['freshness'] == result['issuer_trust'] == 'UNVERIFIED'
    assert not any(result[key] for key in ('route_preview_allowed', 'navigation_allowed', 'automatic_selection_allowed'))
    assert result['manifest_sha256'] == digest(bridge.manifest)
    assert 'paths' not in result and 'paths' not in result['association_report']
    result['association_report']['observations'].clear()
    assert artifact['association_report']['observations']


@pytest.mark.parametrize('field', ['graph_version', 'source_version', 'policy_version', 'engine_sha256',
                                   'manifest_sha256', 'producer_sha256', 'association_report_sha256'])
def test_rehashed_stale_bindings_still_refuse(native_camera, field):
    bridge, _, _, _ = native_camera
    artifact = provenance.build_camera_provenance(bridge)
    artifact[field] = 'f'*64
    with pytest.raises(SurfaceRefused, match='current_evidence_mismatch'):
        provenance.revalidate_camera_provenance(bridge, artifact, expected_sha256=digest(artifact))


def test_changed_direction_and_laundered_unknowns_refuse(native_camera):
    bridge, _, _, _ = native_camera
    artifact = provenance.build_camera_provenance(bridge)
    for mutation in ('direction', 'unresolved', 'permission'):
        changed = copy.deepcopy(artifact)
        if mutation == 'direction':
            row = changed['association_report']['observations'][0]
            row['candidate_directed_edge_keys'] = [key ^ 1 for key in row['candidate_directed_edge_keys']]
        elif mutation == 'unresolved':
            changed['association_report']['observations'].pop()
        else:
            changed['navigation_allowed'] = True
        changed['association_report_sha256'] = digest(changed['association_report'])
        with pytest.raises(SurfaceRefused, match='current_evidence_mismatch'):
            provenance.revalidate_camera_provenance(bridge, changed, expected_sha256=digest(changed))


def test_unpinned_artifact_edit_refuses_without_recomputing(native_camera, monkeypatch):
    bridge, _, _, _ = native_camera
    artifact = provenance.build_camera_provenance(bridge)
    expected = digest(artifact)
    artifact['schema'] = True
    def fail(*args):
        raise AssertionError('modified artifact must refuse before association work')
    monkeypatch.setattr(provenance, 'build_camera_provenance', fail)
    with pytest.raises(SurfaceRefused, match='artifact_changed'):
        provenance.revalidate_camera_provenance(bridge, artifact, expected_sha256=expected)


def test_unprimed_inventory_refuses_retained_artifact(native_camera, monkeypatch):
    bridge, _, _, _ = native_camera
    artifact = provenance.build_camera_provenance(bridge)
    monkeypatch.setattr(bridge, '_surface_inventory_identity', None)
    with pytest.raises(SurfaceRefused, match='native_inventory_unprimed'):
        provenance.revalidate_camera_provenance(bridge, artifact, expected_sha256=digest(artifact))


@pytest.mark.parametrize('changed_file', ['source', 'graph', 'import_log'])
def test_retained_artifact_cannot_hide_changed_underlying_files(native_camera, changed_file):
    from pathlib import Path
    from prototypes.graphhopper11.isolated_app import Refused
    bridge, _, _, _ = native_camera
    artifact = provenance.build_camera_provenance(bridge)
    paths = dict(source=Path(bridge.manifest['paths']['source']),
                 graph=Path(bridge.manifest['paths']['graph']) / 'properties',
                 import_log=bridge.surface_context.log)
    path = paths[changed_file]
    original = path.read_bytes()
    try:
        path.write_bytes(original + b'changed')
        with pytest.raises((Refused, SurfaceRefused)):
            provenance.revalidate_camera_provenance(bridge, artifact, expected_sha256=digest(artifact))
    finally:
        path.write_bytes(original)
