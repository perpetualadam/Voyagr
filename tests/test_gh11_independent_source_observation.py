"""Source proof is independent of the user's optional unpaved exclusion."""
import copy
import json
import os
from pathlib import Path
from unittest.mock import Mock
import xml.etree.ElementTree as ET

import pytest

from test_gh11_camera_association import camera_source
from test_gh11_camera_preview import policy
from prototypes.graphhopper11.isolated_app import LocalJavaBridge, Refused, PolicyRefused, build_manifest

pytestmark=pytest.mark.skipif(not os.environ.get('GH11_PROTOTYPE_JAR'),reason='Pinned GH11 JAR required')


def observed_source(surface):
    tree=ET.fromstring(camera_source())
    tree.remove(tree.find('./relation[@id="501"]'))
    tree.remove(tree.find('./node[@id="92"]'));tree.remove(tree.find('./node[@id="94"]'))
    tree.find('./node[@id="93"]/tag[@k="highway"]').set('v','speed_camera')
    tree.find('./relation[@id="502"]/member[@role="from"]').set('ref','52')
    tree.find('./relation[@id="502"]/member[@role="to"]').set('ref','51')
    ET.SubElement(tree.find('./node[@id="3"]'),'tag',k='highway',v='traffic_signals')
    tree.extend(ET.fromstring('''<osm>
      <node id="41" lat="0.005" lon="0.01"/><node id="42" lat="0.0051" lon="0.01"/>
      <node id="43" lat="-0.005" lon="0.01"/><node id="44" lat="-0.0051" lon="0.01"/>
      <way id="15"><nd ref="1"/><nd ref="41"/><nd ref="2"/><tag k="highway" v="residential"/></way>
      <way id="16"><nd ref="41"/><nd ref="42"/><tag k="highway" v="residential"/></way>
      <way id="17"><nd ref="1"/><nd ref="43"/><nd ref="2"/><tag k="highway" v="residential"/></way>
      <way id="18"><nd ref="43"/><nd ref="44"/><tag k="highway" v="residential"/></way>
    </osm>'''))
    for way in tree.findall('way'):
        if way.find('./tag[@k="highway"]') is None:continue
        for tag in way.findall('./tag[@k="surface"]'):way.remove(tag)
        if surface!='missing':ET.SubElement(way,'tag',k='surface',v=surface)
    tree[:]=sorted(tree,key=lambda e:({'node':0,'way':1,'relation':2}[e.tag],int(e.get('id'))))
    return ET.tostring(tree)


@pytest.fixture(scope='module',params=['missing','gravel'])
def observed_preview(request,tmp_path_factory):
    from prototypes.graphhopper11.surface_routing import prepare_observed_import
    primer={'id':'inventory','points':[[0,0],[0,.02]],'observe_source':True,'max_snap_distance_m':1}
    camera=dict(primer,id='camera',no_speed_cameras=True)
    registry={'cases':[primer,camera,dict(camera,id='reverse',points=[[0,.02],[0,0]]),
        dict(camera,id='camera_alternatives',alternatives=True),
        dict(primer,id='crossing',no_railway_crossings=True),dict(primer,id='signal',no_traffic_lights=True),
        dict(camera,id='combined',no_red_light_cameras=True,no_railway_crossings=True,no_traffic_lights=True),
        dict(camera,id='camera_unpaved',no_unpaved=True),
        dict(camera,id='via',points=[[0,0],[.003,.01],[0,.02]],stop_preview_mode='continuous_no_turn_reset')],
        'camera_inventory_case':'inventory','crossing_inventory_case':'inventory','signal_inventory_case':'inventory'}
    manifest=prepare_observed_import(os.environ['GH11_PROTOTYPE_JAR'],tmp_path_factory.mktemp('source-'+request.param),observed_source(request.param),registry)
    return manifest,request.param


@pytest.mark.parametrize('case,categories',[('inventory',()),('camera',('speed_cameras',)),
    ('camera_alternatives',('speed_cameras',)),('crossing',('railway_crossings',)),
    ('signal',('traffic_lights',)),('combined',('speed_cameras','red_light_cameras','railway_crossings','traffic_lights'))])
def test_geometry_observation_does_not_require_paving_or_disable_hazard_rules(observed_preview,case,categories):
    manifest,_=observed_preview;bridge=LocalJavaBridge(manifest)
    result=bridge.route(case,policy(*categories))
    assert bridge.surface_context.allowed==()
    assert all(r['state']=='COMPILED' for r in result['policy_report']['rules'])
    assert len(result['candidates'])==(3 if case=='camera_alternatives' else 1)
    for row in result['candidates']:
        evidence=row['source_geometry_evidence']
        assert evidence['status']=='MATCHED_EXACT_QUANTIZED_SOURCE_POLYLINE'
        assert evidence['paving_verification']=='UNVERIFIED' and evidence['surface_exclusion']=='NOT_SELECTED'
        assert 'source_surface_evidence' not in row
        assert not set(result['blocked_edge_keys']).intersection(row['directed_edge_keys'])
        assert not row['navigation_allowed']
    if categories:
        baseline=bridge.route('inventory')['candidates'][0]
        assert set(result['blocked_edge_keys']).intersection(baseline['directed_edge_keys'])
    assert not result['navigation_allowed']


def test_opposite_camera_direction_remains_independent(observed_preview):
    manifest,_=observed_preview;bridge=LocalJavaBridge(manifest)
    rows=bridge._camera_report['observations']
    reverse_keys=next(row['candidate_directed_edge_keys'] for row in rows if row['category']=='red_light_cameras')
    result=bridge.route('reverse',policy('speed_cameras'))
    assert set(reverse_keys)<=set(result['candidates'][0]['directed_edge_keys'])


def test_selected_unpaved_is_still_strict_and_observation_cannot_grant_it(observed_preview,monkeypatch):
    manifest,_=observed_preview;bridge=LocalJavaBridge(manifest)
    with pytest.raises(Refused):bridge.route('camera_unpaved',policy('speed_cameras','unpaved'))
    execute=Mock(side_effect=AssertionError('Unregistered selected rule must not route'))
    monkeypatch.setattr(bridge,'_execute',execute)
    with pytest.raises(PolicyRefused):bridge.route('camera',policy('speed_cameras','unpaved'))
    execute.assert_not_called()


@pytest.mark.parametrize('fault',['flag','inventory','blocks','last_candidate'])
def test_observation_and_hazard_cache_proof_reject_corruption(observed_preview,monkeypatch,fault):
    manifest,_=observed_preview;bridge=LocalJavaBridge(manifest);selected=policy('speed_cameras')
    bridge.route('camera_alternatives',selected)
    cached=bridge.cache[bridge.binding('camera_alternatives',selected)][1]['cases'][0]
    if fault=='flag':cached['observe_source']=False
    elif fault=='inventory':cached['surface_inventory'].pop()
    elif fault=='blocks':cached['blocked_edge_keys']=[]
    else:cached['candidates'][-1]=copy.deepcopy(bridge.cache[bridge.binding('inventory')][1]['cases'][0]['candidates'][0])
    execute=Mock(side_effect=AssertionError('No weak retry'));monkeypatch.setattr(bridge,'_execute',execute)
    with pytest.raises(Refused,match='cached_evidence_refused'):bridge.route('camera_alternatives',selected)
    execute.assert_not_called()


@pytest.mark.parametrize('kind',['primary','via','stop'])
def test_full_settings_restore_and_reroute_keep_surface_choice(observed_preview,kind):
    from prototypes.graphhopper11.app_request_bridge import RegisteredAppRequestBridge
    manifest,_=observed_preview;adapter=RegisteredAppRequestBridge(LocalJavaBridge(manifest))
    body={'start':'0,0','end':'0,0.02','avoid_caz':False,'avoid_unpaved':False,'avoidance_mode':'mandatory',
        'avoidance_requirements':policy('speed_cameras')['requirements'],'via_points':[],'stops':[]}
    case='camera'
    if kind!='primary':
        case='via';visit={'lat':.003,'lon':.01,'type':kind,'provenance':'coordinates','original_index':0}
        if kind=='stop':visit['duration']=0
        body['via_points' if kind=='via' else 'stops']=[visit]
    versions={key:manifest[key] for key in ('graph_version','source_version','policy_version')}
    calculated=adapter.calculate(case,body,versions);restored=adapter.restore(calculated['plan_reference'])
    reroute=adapter.calculate(case,dict(body,is_reroute=True,force_refresh=True),versions)
    assert restored['plan_reference']==calculated['plan_reference']
    assert reroute['request_binding']!=calculated['request_binding']
    for result in (calculated,restored,reroute):
        assert result['app_request_context']['app_request']['avoid_unpaved'] is False
        assert all(row['gh11_evidence']['source_geometry_evidence']['surface_exclusion']=='NOT_SELECTED' for row in result['app_preview']['routes'])
        assert not result['navigation_allowed']


def test_client_cannot_supply_operator_observation_flag(observed_preview,monkeypatch):
    from prototypes.graphhopper11.app_request_bridge import RegisteredAppRequestBridge
    manifest,_=observed_preview;bridge=LocalJavaBridge(manifest);adapter=RegisteredAppRequestBridge(bridge)
    versions={key:manifest[key] for key in ('graph_version','source_version','policy_version')}
    execute=Mock();monkeypatch.setattr(bridge,'_execute',execute)
    with pytest.raises(Refused,match='app_request_contract'):
        adapter.calculate('camera',{'start':'0,0','end':'0,0.02','observe_source':True},versions)
    execute.assert_not_called()


@pytest.mark.skipif(os.environ.get('GH11_BROWSER_ACCEPTANCE')!='1',reason='Explicit Chromium acceptance required')
def test_real_chromium_camera_preview_keeps_unpaved_off_and_refuses_unsupported_toggle(observed_preview,monkeypatch):
    manifest,_=observed_preview
    from prototypes.graphhopper11.isolated_app import create_app
    from test_gh11_isolated_app import _run_real_browser
    _run_real_browser(create_app(manifest,password='f'*64),monkeypatch,'browser-source-observation-acceptance.cjs','PASS_INDEPENDENT_SOURCE_HTTP',{'execute':2,'validate':2})


@pytest.fixture(scope='module')
def shallow_curve_preview(tmp_path_factory):
    """A 0.11m bend that GH11's default 0.5m import simplifier removes."""
    from prototypes.graphhopper11.surface_routing import prepare_observed_import
    tree = ET.fromstring(observed_source('missing'))
    ET.SubElement(tree, 'node', id='101', lat='0.000001', lon='0.002')
    road = tree.find('./way[@id="10"]')
    road.insert(1, ET.Element('nd', ref='101'))
    tree[:] = sorted(tree, key=lambda e: ({'node': 0, 'way': 1, 'relation': 2}[e.tag], int(e.get('id'))))
    raw = ET.tostring(tree)
    baseline = {'id': 'inventory', 'points': [[0, 0], [0, .02]],
                'observe_source': True, 'max_snap_distance_m': 1}
    camera = dict(baseline, id='camera', no_speed_cameras=True)
    registry = {'cases': [baseline, camera,
                         dict(baseline, id='reverse', points=[[0, .02], [0, 0]]),
                         dict(camera, id='camera_reverse', points=[[0, .02], [0, 0]])],
                'camera_inventory_case': 'inventory'}
    manifest = prepare_observed_import(os.environ['GH11_PROTOTYPE_JAR'],
        tmp_path_factory.mktemp('shallow-source-curve'), raw, registry)
    return manifest, raw


def test_native_import_retains_shallow_source_vertex_for_strict_inventory(shallow_curve_preview):
    from prototypes.graphhopper11.surface_routing import _point
    manifest, raw = shallow_curve_preview
    bridge = LocalJavaBridge(manifest)
    inventory, _ = bridge._surface_observation
    road_edges = [row for row in inventory if row['osm_way_id'] == 10]
    assert any(_point([.002, .000001]) in [_point(point) for point in row['geometry']]
               for row in road_edges)
    assert Path(manifest['paths']['source']).read_bytes() == raw
    assert bridge.surface_context.allowed == ()


@pytest.mark.parametrize('baseline,selected', [('inventory', 'camera'), ('reverse', 'camera_reverse')])
def test_shallow_curve_keeps_camera_exclusions_and_unknown_paving(shallow_curve_preview, baseline, selected):
    manifest, _ = shallow_curve_preview
    bridge = LocalJavaBridge(manifest)
    before = bridge.route(baseline)
    avoided = bridge.route(selected, policy('speed_cameras'))
    assert len(before['candidates']) == len(avoided['candidates']) == 1
    blocked = set(avoided['blocked_edge_keys'])
    if baseline == 'inventory':
        assert blocked.intersection(before['candidates'][0]['directed_edge_keys'])
    for result in (before, avoided):
        for candidate in result['candidates']:
            evidence = candidate['source_geometry_evidence']
            assert evidence['status'] == 'MATCHED_EXACT_QUANTIZED_SOURCE_POLYLINE'
            assert evidence['surface_exclusion'] == 'NOT_SELECTED'
            assert evidence['paving_verification'] == 'UNVERIFIED'
            assert not candidate['navigation_allowed']
        assert not result['navigation_allowed']
    assert not blocked.intersection(avoided['candidates'][0]['directed_edge_keys'])
    with pytest.raises(PolicyRefused):
        bridge.route(selected, policy('speed_cameras', 'unpaved'))


def test_shallow_curve_inventory_cannot_silently_drop_source_vertex(shallow_curve_preview):
    from prototypes.graphhopper11.surface_policy import SurfaceRefused
    from prototypes.graphhopper11.surface_routing import _point
    manifest, _ = shallow_curve_preview
    bridge = LocalJavaBridge(manifest)
    inventory, count = copy.deepcopy(bridge._surface_observation)
    target = next(row for row in inventory if row['osm_way_id'] == 10
                  and _point([.002, .000001]) in [_point(p) for p in row['geometry']])
    target['geometry'] = [p for p in target['geometry'] if _point(p) != _point([.002, .000001])]
    with pytest.raises(SurfaceRefused, match='surface_edge_association_unverified'):
        bridge.surface_context.inventory(inventory, count)
