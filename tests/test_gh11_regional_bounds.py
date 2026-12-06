"""Two-boundary evidence and full native-traversal containment regressions."""
import copy
import hashlib
import json

import pytest

from prototypes.graphhopper11.isolated_app import Refused
from prototypes.graphhopper11.regional_bounds import export_evidence, validate_candidates

OUTER = [-2, -2, 2, 2]
INNER = [-1, -1, 1, 1]


def receipt(tmp_path):
    report = dict(schema=1, status='RETAINED_REGION_EXPORT', source_sha256='a'*64,
        parent_sha256='b'*64, requested_bounds=OUTER, parent_revalidated=True,
        relevant_parent_reference_closure=True,
        initial_selection='simple_one_pass_then_verified_full_reference_completion')
    path = tmp_path / 'export.json'
    path.write_text(json.dumps(report))
    return path, hashlib.sha256(path.read_bytes()).hexdigest()


def test_pinned_receipt_and_both_bounds_are_bound(tmp_path):
    path, sha = receipt(tmp_path)
    evidence = export_evidence(path, sha, 'a'*64, OUTER, INNER)
    assert evidence['selection_bounds'] == OUTER
    assert evidence['route_bounds'] == INNER
    path.write_text(path.read_text() + ' ')
    with pytest.raises(Refused, match='evidence_invalid'):
        export_evidence(path, sha, 'a'*64, OUTER, INNER)


@pytest.mark.parametrize('fault', ['source', 'digest', 'parent', 'closure', 'selection', 'duplicate', 'missing'])
def test_receipt_faults_refuse(tmp_path, fault):
    path, sha = receipt(tmp_path)
    source = 'a'*64
    if fault == 'source':
        source = 'c'*64
    elif fault == 'digest':
        sha = 'c'*64
    elif fault == 'missing':
        path.unlink()
    else:
        report = json.loads(path.read_text())
        if fault == 'parent': report['parent_revalidated'] = False
        if fault == 'closure': report['relevant_parent_reference_closure'] = False
        if fault == 'selection': report['requested_bounds'] = INNER
        text = json.dumps(report)
        if fault == 'duplicate': text = text[:-1] + ', "schema": 1}'
        path.write_text(text)
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
    with pytest.raises(Refused):
        export_evidence(path, sha, source, OUTER, INNER)


@pytest.mark.parametrize('inner', [OUTER, [-3,-1,1,1], [0,0,0,1], [0,0,float('nan'),1]])
def test_inner_bounds_require_strict_nesting(tmp_path, inner):
    path, sha = receipt(tmp_path)
    with pytest.raises(Refused):
        export_evidence(path, sha, 'a'*64, OUTER, inner)


def candidate(points=None):
    coords = points or [[0,0], [.5,.5], [1,1]]
    return dict(geometry=dict(type='LineString', coordinates=coords),
        waypoint_indices=[0,2], edge_intervals=[[0,2,2]],
        query_graph_intervals=[dict(first=0, last=2, traversal=dict(
            query_edge_key=2, original_edge_key=2, base_node=1, adjacent_node=2,
            base_point=coords[0], adjacent_point=coords[-1], virtual=False))])


def test_full_candidate_inside_and_boundary_points_pass():
    validate_candidates(dict(candidates=[candidate()]), INNER)


@pytest.mark.parametrize('fault', ['exit_reenter', 'nan', 'missing_trace', 'wrong_trace',
                                    'simplified', 'missing_geometry', 'snap', 'empty', 'second'])
def test_outside_or_unbound_candidate_refuses(fault):
    row = candidate()
    rows = [row]
    if fault == 'exit_reenter': row['geometry']['coordinates'][1] = [1.5,0]
    elif fault == 'nan': row['geometry']['coordinates'][1] = [float('nan'),0]
    elif fault == 'missing_trace': row.pop('query_graph_intervals')
    elif fault == 'wrong_trace': row['query_graph_intervals'][0]['traversal']['original_edge_key'] = 4
    elif fault == 'simplified': row['geometry']['coordinates'].pop(1)
    elif fault == 'missing_geometry': row.pop('geometry')
    elif fault == 'snap': row['waypoint_indices'] = [1,2]
    elif fault == 'empty': rows = []
    else:
        second = copy.deepcopy(row)
        second['geometry']['coordinates'][1] = [1.5,0]
        rows.append(second)
    with pytest.raises(Refused):
        validate_candidates(dict(candidates=rows), INNER)
