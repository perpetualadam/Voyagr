"""Selected-way pilot controls; native tests use small actual GH11 imports."""
import copy
from pathlib import Path

import pytest

from prototypes.graphhopper11 import country_camera_pilot as pilot
from prototypes.graphhopper11.isolated_app import digest, graph_files, version
from prototypes.graphhopper11.surface_policy import SurfaceRefused
from test_gh11_camera_association import native_camera, snapshot  # noqa: F401


def inventory():
    return dict(selected_way_ids=[10], scanned_edges=9, scan_complete=True,
                rows=[dict(edge_key=2, osm_way_id=10,
                           geometry=[[0, 0], [.004, 0], [.01, 0], [.016, 0], [.02, 0]])])


def test_selected_source_direction_not_device_side(tmp_path):
    report = pilot.match_selected_inventory(snapshot(tmp_path), inventory())
    rows = report['observations']
    assert rows[0]['candidate_directed_edge_keys'] == [2]
    assert rows[1]['candidate_directed_edge_keys'] == [3]
    assert rows[2]['candidate_directed_edge_keys'] == [2]
    assert rows[3]['status'] == 'UNVERIFIED'
    assert report['signal_nodes_without_red_light_relation'] == [94]


@pytest.mark.parametrize('mutation', [
    lambda v: v.update(scan_complete=False),
    lambda v: v.update(selected_way_ids=[11]),
    lambda v: v.update(scanned_edges=True),
    lambda v: v['rows'].append(copy.deepcopy(v['rows'][0])),
    lambda v: v['rows'][0].update(edge_key=True),
    lambda v: v['rows'][0].update(osm_way_id=11),
])
def test_malformed_or_incomplete_observations_refuse(tmp_path, mutation):
    value = inventory(); mutation(value)
    with pytest.raises(SurfaceRefused):
        pilot.match_selected_inventory(snapshot(tmp_path), value)


def test_displaced_simplified_or_missing_geometry_cannot_match(tmp_path):
    source = snapshot(tmp_path)
    for geometry in ([[0, .001], [.02, .001]], [[0, 0]], [[0, 0], [.01, .00001], [.02, 0]]):
        value = inventory()
        value['rows'][0]['geometry'] = geometry
        if len(geometry) == 1:
            with pytest.raises(SurfaceRefused):
                pilot.match_selected_inventory(source, value)
        else:
            assert not pilot.match_selected_inventory(source, value)['observations'][0]['candidate_directed_edge_keys']
    value = inventory(); value['rows'] = []
    assert not pilot.match_selected_inventory(source, value)['observations'][0]['candidate_directed_edge_keys']


def test_interval_overlap_cannot_supply_candidate_keys(tmp_path):
    value = inventory()
    value['rows'].append(dict(edge_key=4, osm_way_id=10, geometry=[[0, 0], [.02, 0]]))
    assert not pilot.match_selected_inventory(snapshot(tmp_path), value)['observations'][0]['candidate_directed_edge_keys']


def test_existing_graph_native_scan_is_read_only_and_directional(native_camera):
    bridge, _, forward, reverse = native_camera
    paths = bridge.manifest['paths']
    expected = dict(source_sha256=digest(paths['source']), config_sha256=digest(paths['config']),
                    graph_version=version(graph_files(paths['graph'])))
    before = graph_files(paths['graph'])
    result = pilot.run_pilot(jar=paths['jar'], config=paths['config'], graph=paths['graph'],
                             source=paths['source'], expected=expected)
    rows = result['observations']
    assert rows[0]['candidate_directed_edge_keys']
    assert set(rows[0]['candidate_directed_edge_keys']) <= set(forward['candidates'][0]['directed_edge_keys'])
    assert not set(rows[0]['candidate_directed_edge_keys']).intersection(reverse['candidates'][0]['directed_edge_keys'])
    assert set(rows[1]['candidate_directed_edge_keys']) == {key ^ 1 for key in rows[0]['candidate_directed_edge_keys']}
    assert result['scanned_edges'] > len(rows[0]['candidate_directed_edge_keys'])
    assert graph_files(paths['graph']) == before
    assert result['coverage'] == result['import_lineage'] == 'UNVERIFIED'
    assert not result['route_preview_allowed'] and not result['navigation_allowed']


def test_stale_expected_graph_refuses_before_native_execution(native_camera, monkeypatch):
    bridge, _, _, _ = native_camera
    paths = bridge.manifest['paths']
    def no_execute(*args, **kwargs):
        raise AssertionError('stale graph must refuse before Java')
    monkeypatch.setattr(pilot, 'bounded_process', no_execute)
    with pytest.raises(SurfaceRefused, match='identity_mismatch'):
        pilot.run_pilot(jar=paths['jar'], config=paths['config'], graph=paths['graph'], source=paths['source'],
                        expected=dict(source_sha256=digest(paths['source']), config_sha256=digest(paths['config']),
                                      graph_version='f'*64))


@pytest.mark.parametrize('options', [{'way_ids': [10, 10]}, {'way_ids': []}, {'way_ids': [True]}])
def test_native_scan_rejects_invalid_way_selection(native_camera, tmp_path, options):
    import json
    import shutil
    from prototypes.graphhopper11.import_provenance import bounded_process
    from prototypes.graphhopper11.isolated_app import RUNNER
    bridge, _, _, _ = native_camera
    paths = bridge.manifest['paths']
    fixture = tmp_path / 'fixture.json'
    fixture.write_text(json.dumps(dict(cases=[], audit_selected_ways=options)))
    response = bounded_process([shutil.which('java'), '-Xmx512m', '--class-path', paths['jar'],
                                str(RUNNER), paths['config'], paths['graph'], str(fixture)],
                               tmp_path, timeout=120)
    assert response['returncode'] != 0
    assert b'VOYAGR_GH11_REGRESSION ' not in response['output']


def test_inputs_changed_during_native_scan_refuse(native_camera, monkeypatch):
    bridge, _, _, _ = native_camera
    paths = bridge.manifest['paths']
    expected = dict(source_sha256=digest(paths['source']), config_sha256=digest(paths['config']),
                    graph_version=version(graph_files(paths['graph'])))
    config = Path(paths['config']); original = config.read_bytes()
    execute = pilot.bounded_process
    def changed(*args, **kwargs):
        result = execute(*args, **kwargs)
        config.write_bytes(original + b'\n#changed\n')
        return result
    monkeypatch.setattr(pilot, 'bounded_process', changed)
    try:
        with pytest.raises(SurfaceRefused, match='pilot_inputs_changed'):
            pilot.run_pilot(jar=paths['jar'], config=paths['config'], graph=paths['graph'],
                            source=paths['source'], expected=expected)
    finally:
        config.write_bytes(original)
