"""Fresh arbitrary two-point previews on an observed, closed small snapshot graph."""
import copy
import os
import xml.etree.ElementTree as ET
from unittest.mock import Mock

import pytest

from prototypes.graphhopper11.isolated_app import LocalJavaBridge, Refused, version
from prototypes.graphhopper11.regional_preview import RegionalSnapshotPreview
from prototypes.graphhopper11.surface_routing import prepare_observed_import
from test_gh11_camera_association import camera_source, native_camera  # noqa: F401

BOUNDS = [-.01, -.01, .03, .02]


def body(start='0.003,0.01', end='0,0.02'):
    return dict(start=start, end=end, avoid_caz=False, avoidance_mode='mandatory',
                avoidance_requirements=[dict(category='speed_cameras', enabled=True, mode='mandatory')],
                routing_mode='auto', vehicle_type='petrol_diesel')


@pytest.fixture(scope='module', params=[False, True], ids=['source-forward', 'source-reverse'])
def observed(request, tmp_path_factory):
    jar = os.environ.get('GH11_PROTOTYPE_JAR')
    if not jar:
        pytest.skip('Pinned local GH11 runtime not supplied')
    tree = ET.fromstring(camera_source(request.param))
    tree.remove(tree.find('./node[@id="92"]'))  # Separate unresolved-record refusal uses original source below.
    manifest = prepare_observed_import(jar, tmp_path_factory.mktemp('region-native'), ET.tostring(tree),
        dict(cases=[dict(id='seed', points=[[0, 0], [0, .02]], observe_source=True, max_snap_distance_m=1)]))
    native = LocalJavaBridge(manifest)
    native.route('seed', force_refresh=True)
    return native


@pytest.fixture
def region(observed):
    return RegionalSnapshotPreview(observed, bounds=BOUNDS, observed_at_epoch=100, valid_until_epoch=200,
                                   isolated=True, clock=lambda: 150)


def test_explicit_factory_contract_before_any_input():
    with pytest.raises(Refused, match='explicit_observed_factory'):
        RegionalSnapshotPreview(None, bounds=BOUNDS, observed_at_epoch=100, valid_until_epoch=200)


@pytest.mark.parametrize('bounds', [[], [0,0,0,1], [0,0,1,float('nan')], [False,0,1,1], [-181,0,1,1]])
def test_invalid_scope_refuses_before_inventory(bounds):
    native = object.__new__(LocalJavaBridge)
    with pytest.raises(Refused, match='bounds_contract'):
        RegionalSnapshotPreview(native, bounds=bounds, observed_at_epoch=100, valid_until_epoch=200, isolated=True)


def test_endpoints_inside_box_do_not_allow_search_graph_to_escape(observed, monkeypatch):
    execute = Mock(side_effect=AssertionError('no native work allowed'))
    monkeypatch.setattr(observed, '_execute', execute)
    with pytest.raises(Refused, match='search_graph_outside_scope'):
        RegionalSnapshotPreview(observed, bounds=[0,-.0001,.02,.0001], observed_at_epoch=100,
                                valid_until_epoch=200, isolated=True, clock=lambda: 150)
    execute.assert_not_called()


def test_any_unresolved_source_camera_refuses_before_request_java(native_camera, monkeypatch):
    native = native_camera[0]
    execute = Mock(side_effect=AssertionError('unresolved record must refuse'))
    monkeypatch.setattr(native, '_execute', execute)
    with pytest.raises(Refused, match='camera_association_unresolved'):
        RegionalSnapshotPreview(native, bounds=BOUNDS, observed_at_epoch=100, valid_until_epoch=200,
                                isolated=True, clock=lambda: 150)
    execute.assert_not_called()


@pytest.mark.parametrize('change', ['outside', 'version', 'via', 'unpaved', 'advisory', 'no_rule', 'profile'])
def test_unsupported_or_uncovered_request_refuses_before_java(region, monkeypatch, change):
    request = body(); identities = dict(region.versions)
    if change == 'outside': request['start'] = '1,1'
    elif change == 'version': identities['graph_version'] = '0'*64
    elif change == 'via': request['via_points'] = [dict(lat=0, lon=.01)]
    elif change == 'unpaved': request['avoid_unpaved'] = True
    elif change == 'profile': request.update(routing_mode='bicycle', vehicle_type='bicycle')
    elif change == 'advisory': request['avoidance_requirements'][0]['mode'] = 'advisory'
    else: request['avoidance_requirements'] = []
    execute = Mock(side_effect=AssertionError('refusal must precede Java'))
    monkeypatch.setattr(region._native, '_execute', execute)
    with pytest.raises(Refused): region.calculate(request, identities)
    execute.assert_not_called()


def test_expiry_and_scope_mutation_refuse(region):
    region._clock = lambda: 200
    with pytest.raises(Refused, match='validity_expired_or_future'): region.calculate(body(), region.versions)
    region._clock = lambda: 150
    region._bounds[0] = -2
    with pytest.raises(Refused, match='context_changed'): region.calculate(body(), region.versions)


def test_new_journeys_and_parallel_road_route_without_modifying_registry(region, observed):
    before = copy.deepcopy(observed.registry)
    first = region.calculate(body(), region.versions)
    second = region.calculate(body(end='0,0'), region.versions)
    parallel = region.calculate(body(start='0.00001,0', end='0.00001,0.02'), region.versions)
    assert observed.registry == before
    assert first['app_request_context']['visits'] != observed.cases['seed']['points']
    assert first['request_binding'] != second['request_binding']
    assert first['plan_reference']['policy_version'] == region.versions['policy_version']
    ways = {row['edge_key']: row['osm_way_id'] for row in region._inventory}
    assert {ways[key & ~1] for key in parallel['candidates'][0]['directed_edge_keys']} == {13}
    assert parallel['navigation_allowed'] is False and parallel['region_scope']['source_scope'] == 'PINNED_OSM_SNAPSHOT_RECORDS_ONLY'
    camera_keys = {key for row in region._camera_report['observations'] if row['category'] == 'speed_cameras'
                   for key in row['candidate_directed_edge_keys']}
    for result in (first, second, parallel):
        assert result['success'] is True
        for candidate in result['candidates']:
            assert candidate['forbidden_traversals'] == 0
            assert not set(candidate['directed_edge_keys']).intersection(camera_keys)
            assert candidate['instruction_details'] and candidate['geometry']['coordinates']
    restored = region.restore(first['plan_reference'])
    assert restored['plan_reference'] == first['plan_reference']
    assert restored['candidates'][0]['directed_edge_keys'] == first['candidates'][0]['directed_edge_keys']
    stale = copy.deepcopy(first['plan_reference']); stale['graph_version'] = '0'*64
    stale['request_binding'] = version({key:value for key,value in stale.items() if key != 'request_binding'})
    with pytest.raises(Refused, match='version_changed'): region.restore(stale)


def test_preflight_performs_no_java_and_preserves_scoped_rules(region, monkeypatch):
    execute = Mock(side_effect=AssertionError('preflight must not launch Java'))
    monkeypatch.setattr(region._native, '_execute', execute)
    result = region.preflight(body(), region.versions)
    assert result['success'] is True and result['navigation_allowed'] is False
    assert result['policy_report']['route_preview_allowed'] is True
    assert result['region_scope']['physical_camera_coverage'] == 'UNVERIFIED'
    execute.assert_not_called()


@pytest.mark.parametrize('now,accepted', [(99,False),(100,True),(199.999,True),(200,False),(float('nan'),False),(True,False)])
def test_validity_window_is_checked_for_every_preflight(region, now, accepted):
    region._clock = lambda: now
    if accepted:
        assert region.preflight(body(), region.versions)['success'] is True
    else:
        with pytest.raises(Refused, match='validity_expired_or_future'):
            region.preflight(body(), region.versions)


def test_busy_does_not_start_another_request(region):
    region._lock.acquire()
    try:
        with pytest.raises(Refused, match='transport_busy'):
            region.calculate(body(), region.versions)
    finally:
        region._lock.release()


def test_restore_binding_rejects_unvalidated_edits(region):
    reference = dict(schema=1, **region.versions, app_request=body(), request_binding='0'*64)
    with pytest.raises(Refused, match='reference_binding'): region.restore(reference)
    reference['schema'] = True
    with pytest.raises(Refused, match='reference_contract'): region.restore(reference)


def test_partial_graph_without_complete_observed_import_is_not_adopted():
    native = object.__new__(LocalJavaBridge)
    native.surface_context = None
    native._surface_observation = None
    with pytest.raises(Refused, match='full_observed_inventory_required'):
        RegionalSnapshotPreview(native, bounds=BOUNDS, observed_at_epoch=100, valid_until_epoch=200,
                                isolated=True, clock=lambda: 150)


@pytest.mark.parametrize('fault', ['geometry', 'expiry_during_query', 'engine'])
def test_failed_fresh_execution_never_returns_partial_or_cached_route(region, monkeypatch, fault):
    from pathlib import Path
    original = LocalJavaBridge._execute
    calls, paths = [], []
    def execute(native, fixture, directory):
        paths.append(Path(fixture))
        calls.append(directory)
        if fault == 'engine':
            raise Refused('engine_refused')
        report = original(native, fixture, directory)
        if report['cases'][0]['id'] == 'region_request':
            if fault == 'geometry':
                report['cases'][0]['candidates'][0]['geometry']['coordinates'] = []
            else:
                region._clock = lambda: 200
        return report
    monkeypatch.setattr(LocalJavaBridge, '_execute', execute)
    with pytest.raises(Refused): region.calculate(body(), region.versions)
    assert len(calls) == (1 if fault == 'engine' else 2)
    assert all(not path.exists() for path in paths)
    assert not region._lock.locked()


def test_tampered_retained_observations_refuse(region):
    region._camera_report['observations'].clear()
    with pytest.raises(Refused, match='context_changed'):
        region.preflight(body(), region.versions)


def test_speed_and_red_light_rules_remain_distinct_from_ordinary_signals(region):
    request = body()
    request['avoidance_requirements'].append(dict(category='red_light_cameras', enabled=True, mode='mandatory'))
    report = region.preflight(request, region.versions)
    rows = {row['category']:row for row in report['policy_report']['rules']}
    assert rows['speed_cameras']['state'] == rows['red_light_cameras']['state'] == 'COMPILED'
    result = region.calculate(request, region.versions)
    assert result['success'] is True and result['navigation_allowed'] is False
    assert region._camera_report['signal_nodes_without_red_light_relation'] == [94]
    assert not any(94 in row.get('device_node_ids', []) for row in region._camera_report['observations'])


def test_authenticated_regional_http_guards_and_duplicate_keys(region, monkeypatch):
    import base64
    from prototypes.graphhopper11.regional_preview import create_regional_app
    app = create_regional_app(region, password='f'*64)
    client = app.test_client()
    headers = {'Authorization': 'Basic ' + base64.b64encode(('prototype:' + 'f'*64).encode()).decode()}
    assert client.get('/api/prototype/regional/context').status_code == 401
    context = client.get('/api/prototype/regional/context', headers=headers)
    assert context.status_code == 200 and context.get_json()['versions'] == region.versions
    assert context.headers['Cache-Control'] == 'private, no-store'
    execute = Mock(side_effect=AssertionError('guard failure must not execute Java'))
    monkeypatch.setattr(LocalJavaBridge, '_execute', execute)
    payload = dict(region.versions, app_request=body())
    assert client.post('/api/prototype/regional/route', json=payload,
                       headers=dict(headers, Origin='https://foreign.invalid')).status_code == 403
    duplicate = '{"app_request":{},"app_request":{}}'
    response = client.post('/api/prototype/regional/route', data=duplicate, content_type='application/json', headers=headers)
    assert response.status_code == 422 and response.get_json()['reason'] == 'regional_json_contract'
    assert client.post('/api/prototype/regional/route', data='x'*4097, content_type='application/json', headers=headers).status_code == 413
    forged = dict(payload, coverage='DECLARED_COMPLETE')
    response = client.post('/api/prototype/regional/route', json=forged, headers=headers)
    assert response.status_code == 422 and response.get_json()['reason'] == 'regional_json_contract'
    payload['app_request']['avoid_unpaved'] = True
    response = client.post('/api/prototype/regional/route', json=payload, headers=headers)
    assert response.status_code == 422 and response.get_json()['navigation_allowed'] is False
    execute.assert_not_called()


def test_real_regional_http_calculation_and_fresh_restoration(region):
    import base64
    from prototypes.graphhopper11.regional_preview import create_regional_app
    app = create_regional_app(region, password='f'*64)
    client = app.test_client()
    headers = {'Authorization': 'Basic ' + base64.b64encode(('prototype:' + 'f'*64).encode()).decode()}
    payload = dict(region.versions, app_request=body())
    assert client.post('/api/prototype/regional/policy', json=payload, headers=headers).status_code == 200
    response = client.post('/api/prototype/regional/route', json=payload, headers=headers)
    assert response.status_code == 200 and response.get_json()['navigation_allowed'] is False
    first = response.get_json()
    restored = client.post('/api/prototype/regional/restore', json=first['plan_reference'], headers=headers)
    assert restored.status_code == 200
    assert restored.get_json()['plan_reference'] == first['plan_reference']
    assert restored.get_json()['candidates'][0]['directed_edge_keys'] == first['candidates'][0]['directed_edge_keys']


def test_two_bounds_real_native_route_and_fresh_restore(observed, tmp_path):
    import hashlib
    import json
    receipt = tmp_path / 'export.json'
    receipt.write_text(json.dumps(dict(schema=1, status='RETAINED_REGION_EXPORT',
        source_sha256=observed.manifest['source_version'], parent_sha256='b'*64,
        requested_bounds=BOUNDS, parent_revalidated=True,
        relevant_parent_reference_closure=True,
        initial_selection='simple_one_pass_then_verified_full_reference_completion')))
    sha = hashlib.sha256(receipt.read_bytes()).hexdigest()
    inner = [-.001, .000005, .021, .004]
    region = RegionalSnapshotPreview(observed, bounds=BOUNDS, route_bounds=inner,
        export_receipt=receipt, export_receipt_sha256=sha,
        observed_at_epoch=100, valid_until_epoch=200, isolated=True, clock=lambda: 150)
    request = body(start='0.00001,0', end='0.00001,0.02')
    result = region.calculate(request, region.versions)
    assert result['success'] is True and result['navigation_allowed'] is False
    assert result['region_scope']['route_bounds'] == inner
    assert any(p[1] < inner[1] for row in region._inventory for p in row['geometry'])
    assert region.restore(result['plan_reference'])['plan_reference'] == result['plan_reference']
    outside = body(start='0.006,0.01')
    with pytest.raises(Refused, match='request_outside_scope'):
        region.calculate(outside, region.versions)
    receipt.write_text(receipt.read_text() + ' ')
    with pytest.raises(Refused, match='export_evidence_invalid'):
        region.restore(result['plan_reference'])


@pytest.mark.parametrize('kind', ['way', 'node', 'relation'])
@pytest.mark.parametrize('outside', [False, True], ids=['inside-route-box', 'outside-route-box'])
def test_unsupported_marker_refuses_factory_with_known_matched_cameras(tmp_path, kind, outside):
    import hashlib
    import json
    jar = os.environ.get('GH11_PROTOTYPE_JAR')
    if not jar:
        pytest.skip('Pinned local GH11 runtime not supplied')
    tree = ET.fromstring(camera_source())
    tree.remove(tree.find('./node[@id="92"]'))
    if kind == 'way':
        # Footway 200 lies outside the inner box; road 11 lies inside it.
        marker = tree.find('./way[@id="%s"]' % ('200' if outside else '11'))
        ET.SubElement(marker, 'tag', k='enforcement', v='maxspeed')
    else:
        marker = ET.SubElement(tree, kind, id='999',
            **(dict(lat='0.008' if outside else '0.002', lon='0.01') if kind == 'node' else {}))
        ET.SubElement(marker, 'tag', k='type' if kind == 'node' else 'highway',
                      v='enforcement' if kind == 'node' else 'speed_camera')
    tree[:] = sorted(tree, key=lambda e: ({'node':0,'way':1,'relation':2}[e.tag], int(e.get('id'))))
    raw = ET.tostring(tree)
    manifest = prepare_observed_import(jar, tmp_path, raw, dict(cases=[
        dict(id='seed', points=[[0,0],[0,.02]], observe_source=True, max_snap_distance_m=1)]))
    native = LocalJavaBridge(manifest)
    native.route('seed', force_refresh=True)
    receipt = tmp_path / 'export.json'
    receipt.write_text(json.dumps(dict(schema=1, status='RETAINED_REGION_EXPORT',
        source_sha256=hashlib.sha256(raw).hexdigest(), parent_sha256='b'*64,
        requested_bounds=BOUNDS, parent_revalidated=True, relevant_parent_reference_closure=True,
        initial_selection='simple_one_pass_then_verified_full_reference_completion')))
    with pytest.raises(Refused, match='camera_association_unresolved'):
        RegionalSnapshotPreview(native, bounds=BOUNDS, route_bounds=[-.005,-.005,.025,.005],
            export_receipt=receipt, export_receipt_sha256=hashlib.sha256(receipt.read_bytes()).hexdigest(),
            observed_at_epoch=100, valid_until_epoch=200, isolated=True, clock=lambda:150)


@pytest.mark.skipif(os.environ.get('GH11_BROWSER_ACCEPTANCE') != '1', reason='Explicit isolated Chromium acceptance not requested')
def test_real_chromium_full_uk_regional_calculate_save_and_fresh_request(observed, tmp_path):
    from test_gh11_isolated_app import _run_full_uk_browser
    evidence = _run_full_uk_browser(observed.manifest, tmp_path, 'uk-regional-acceptance.cjs', tls=True, regional=True)
    assert evidence['status'] == 'PASS_REGIONAL_UK_CALCULATE'
    assert evidence['engine'] == 3
    assert evidence['fresh_restored_request'] and evidence['device_save_reload_inspection']
    assert evidence['failed_replacement_retained'] and evidence['navigation_allowed'] is False
    assert evidence['physical_phone_acceptance'] == 'UNVERIFIED'
