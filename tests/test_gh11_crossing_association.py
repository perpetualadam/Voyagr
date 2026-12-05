"""Exact source membership and actual pinned-GH11 inventory; never route authority."""
import copy
import hashlib
import os
from unittest.mock import Mock

import pytest

from prototypes.graphhopper11 import surface_policy as source
from prototypes.graphhopper11.crossing_association import source_memberships, associate_inventory

RAW = b'''<osm version="0.6">
<node id="1" lat="0" lon="0"/><node id="2" lat="0" lon="0.02"/>
<node id="3" lat="0" lon="0.01"><tag k="railway" v="level_crossing"/></node>
<node id="4" lat="0.003" lon="0.01"/><node id="5" lat="0.004" lon="0.01"/>
<node id="6" lat="-0.002" lon="0.01"/>
<node id="7" lat="0.006" lon="0.01"><tag k="railway" v="crossing"/></node>
<node id="8" lat="0.006" lon="0.009"/><node id="9" lat="0.006" lon="0.011"/>
<node id="10" lat="0.005" lon="0.01"/><node id="11" lat="0.007" lon="0.01"/>
<node id="21" lat="0.00001" lon="0"/><node id="22" lat="0.00001" lon="0.01"/><node id="23" lat="0.00001" lon="0.02"/>
<node id="30" lat="-0.001" lon="0.009"/><node id="31" lat="0" lon="0.01"/><node id="32" lat="0.001" lon="0.011"/>
<way id="10"><nd ref="1"/><nd ref="3"/><nd ref="2"/><tag k="highway" v="primary"/><tag k="surface" v="asphalt"/></way>
<way id="11"><nd ref="1"/><nd ref="4"/><nd ref="2"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
<way id="12"><nd ref="4"/><nd ref="5"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
<way id="13"><nd ref="21"/><nd ref="22"/><nd ref="23"/><tag k="highway" v="primary"/><tag k="surface" v="asphalt"/></way>
<way id="14"><nd ref="30"/><nd ref="31"/><nd ref="32"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/><tag k="bridge" v="yes"/><tag k="layer" v="1"/></way>
<way id="100"><nd ref="6"/><nd ref="3"/><nd ref="4"/><tag k="railway" v="rail"/></way>
<way id="101"><nd ref="10"/><nd ref="7"/><nd ref="11"/><tag k="railway" v="rail"/></way>
<way id="200"><nd ref="8"/><nd ref="7"/><nd ref="9"/><tag k="highway" v="footway"/></way>
</osm>'''


def snapshot(tmp_path, raw=RAW):
    path = tmp_path/'source.osm'
    path.write_bytes(raw)
    return source.load_source(path, hashlib.sha256(raw).hexdigest())


def test_source_shared_node_excludes_nearby_parallel_bridge_and_footpath(tmp_path):
    rows = source_memberships(snapshot(tmp_path))
    road, foot = rows
    assert road['osm_node_id'] == 3 and road['status'] == 'SOURCE_SHARED_NODE'
    assert road['road_way_ids'] == [10] and road['rail_way_ids'] == [100]
    assert not road['foot_way_ids']
    assert foot['osm_node_id'] == 7 and foot['status'] == 'FOOTPATH_ONLY'
    assert foot['road_way_ids'] == [] and foot['foot_way_ids'] == [200]
    assert all('directed_edge_keys' not in row for row in rows)


@pytest.mark.parametrize('old,new,reason', [
    (b'<nd ref="3"/><nd ref="4"/><tag k="railway"', b'<nd ref="31"/><nd ref="4"/><tag k="railway"', 'crossing_shared_road_rail_node_missing'),
    (b'<tag k="railway" v="level_crossing"/>', b'<tag k="railway" v="level_crossing"/><tag k="layer" v="1"/>', 'crossing_grade_context'),
    (b'<tag k="railway" v="level_crossing"/>', b'<tag k="railway" v="level_crossing"/><tag k="railway:conditional" v="crossing @ (night)"/>', 'crossing_classification_context'),
    (b'<tag k="railway" v="level_crossing"/>', b'<tag k="railway" v="crossing"/>', 'crossing_pedestrian_tag_on_road'),
    (b'<tag k="highway" v="primary"/>', b'<tag k="highway" v="future_road"/>', 'crossing_road_kind_unknown'),
])
def test_ambiguous_source_context_stays_unverified(tmp_path, old, new, reason):
    row = source_memberships(snapshot(tmp_path, RAW.replace(old,new,1)))[0]
    assert row['status'] == 'UNVERIFIED' and row['reason'] == reason


def test_road_split_at_crossing_keeps_both_source_ways(tmp_path):
    raw = RAW.replace(b'<nd ref="1"/><nd ref="3"/><nd ref="2"/>', b'<nd ref="1"/><nd ref="3"/>', 1)
    raw = raw.replace(b'</osm>', b'<way id="15"><nd ref="3"/><nd ref="2"/><tag k="highway" v="primary"/></way></osm>')
    row = source_memberships(snapshot(tmp_path,raw))[0]
    assert row['road_way_ids'] == [10,15] and row['status'] == 'SOURCE_SHARED_NODE'


def test_relation_and_foot_access_context_are_not_silently_discarded(tmp_path):
    relation=b'<relation id="500"><member type="way" ref="10" role=""/><tag k="type" v="restriction"/></relation>'
    row=source_memberships(snapshot(tmp_path,RAW.replace(b'</osm>',relation+b'</osm>')))[0]
    assert row['status']=='UNVERIFIED' and row['reason']=='crossing_relation_context'
    raw=RAW.replace(b'<tag k="highway" v="footway"/>',b'<tag k="highway" v="footway"/><tag k="motor_vehicle" v="yes"/>')
    row=source_memberships(snapshot(tmp_path,raw))[1]
    assert row['status']=='UNVERIFIED' and row['reason']=='crossing_foot_access_context'


@pytest.mark.parametrize('old,new',[
    (b'<node id="1"',b'<node id="01"'),
    (b'<node id="2"',b'<node id="1"'),
    (b'<node id="1"',b'<node visible="false" id="1"'),
    (b'lat="0" lon="0"',b'lat="nan" lon="0"'),
    (b'<nd ref="1"/>',b'<nd ref="999"/>'),
    (b'<nd ref="1"/><nd ref="3"/>',b'<nd ref="1"/><nd ref="1"/>'),
    (b'<tag k="railway" v="level_crossing"/>',b'<tag k="railway:conditional" v="level_crossing @ (night)"/>'),
])
def test_malformed_source_refuses(tmp_path,old,new):
    with pytest.raises(source.SurfaceRefused):
        source_memberships(snapshot(tmp_path,RAW.replace(old,new,1)))


def test_stale_source_and_empty_map_do_not_grant_absence_authority(tmp_path):
    snap=snapshot(tmp_path)
    snap._path.write_bytes(RAW+b'\n')
    with pytest.raises(source.SurfaceRefused,match='surface_source_changed'):
        source_memberships(snap)
    raw=RAW.replace(b'v="level_crossing"',b'v="rail"').replace(b'v="crossing"',b'v="rail"')
    assert source_memberships(snapshot(tmp_path,raw))==[]


@pytest.fixture(scope='module')
def native_inventory(tmp_path_factory):
    jar=os.environ.get('GH11_PROTOTYPE_JAR')
    if not jar: pytest.skip('Pinned local GH11 JAR not supplied')
    from prototypes.graphhopper11.surface_routing import prepare_observed_import
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge
    registry={'cases':[{'id':'crossing','points':[[0,0],[0,.02]],'no_unpaved':True,'max_snap_distance_m':1}],
              'associations':[{'id':'road','points':[[0,0],[0,.01],[0,.02]],'expected_osm_way_ids':[10],'max_snap_distance_m':1}]}
    manifest=prepare_observed_import(jar,tmp_path_factory.mktemp('crossing-native'),RAW,registry)
    bridge=LocalJavaBridge(manifest)
    reports=[];execute=bridge._execute
    def capture(*args):
        report=execute(*args);reports.append(copy.deepcopy(report));return report
    bridge._execute=capture
    route=bridge.route('crossing')
    assert route['candidates'] and not route['navigation_allowed']
    return bridge,reports[0]['cases'][0]


def test_actual_native_preserved_crossing_matches_only_shared_source_road(native_inventory):
    bridge,native=native_inventory
    report=associate_inventory(bridge,native['surface_inventory'],native['surface_graph_edges'])
    road,foot=report['crossings']
    assert road['status']=='MATCHED_SHARED_SOURCE_NODE_AND_OBSERVED_EDGE'
    edge_to_way={edge['edge_key']:edge['osm_way_id'] for edge in native['surface_inventory']}
    assert road['directed_edge_keys']
    assert all(edge_to_way[key & ~1]==10 for key in road['directed_edge_keys'])
    assert set(road['directed_edge_keys'])=={key ^ 1 for key in road['directed_edge_keys']}
    assert any(edge['osm_way_id']==13 for edge in native['surface_inventory'])
    assert any(edge['osm_way_id']==14 for edge in native['surface_inventory'])
    # Bounded proof imports now retain even collinear source crossing vertices.
    assert any([.01,0] in edge['geometry'] for edge in native['surface_inventory'] if edge['osm_way_id']==10)
    assert foot['status']=='FOOTPATH_ONLY' and not foot['directed_edge_keys']
    assert report['source_version']==bridge.manifest['source_version']
    assert report['graph_version']==bridge.manifest['graph_version']
    assert report['inventory_identity'] and report['validator_version'] and report['import_receipt_identity']
    assert report['mandatory_avoidance']=='UNVERIFIED' and report['hazard_coverage']=='UNVERIFIED'
    assert not report['routing_allowed'] and not report['navigation_allowed']


def test_synthetic_collinear_reduction_cannot_replace_bound_native_inventory(native_inventory):
    # Explicit synthetic representation control, not another observed GH import.
    bridge,native=native_inventory
    rows=copy.deepcopy(native['surface_inventory'])
    road_edges=[edge for edge in rows if edge['osm_way_id']==10]
    assert any([.01,0] in edge['geometry'] for edge in road_edges)
    for edge in road_edges:
        edge['geometry']=[point for point in edge['geometry'] if point!=[.01,0]]
        assert len(edge['geometry'])>=2
    inventory,_,reduced_identity=bridge.surface_context.inventory(rows,native['surface_graph_edges'])
    assert all(inventory[edge['edge_key']]['osm_way_id']==10 for edge in road_edges)
    assert reduced_identity!=bridge._surface_inventory_identity
    # Geometric equivalence cannot authorize replacing already-bound observations.
    with pytest.raises(source.SurfaceRefused,match='crossing_native_inventory_changed'):
        associate_inventory(bridge,rows,native['surface_graph_edges'])


@pytest.mark.parametrize('fault',['missing','wrong_way','displaced','duplicate','truncated'])
def test_corrupt_native_inventory_refuses(native_inventory,fault):
    bridge,native=native_inventory
    rows=copy.deepcopy(native['surface_inventory']);count=native['surface_graph_edges']
    if fault=='missing':rows.pop()
    elif fault=='wrong_way':rows[0]['osm_way_id']=999
    elif fault=='displaced':rows[0]['geometry'][0][0]+=.0001
    elif fault=='duplicate':rows[1]['edge_key']=rows[0]['edge_key']
    else:rows[0]['geometry']=rows[0]['geometry'][:1]
    with pytest.raises(source.SurfaceRefused):
        associate_inventory(bridge,rows,count)


def test_association_does_not_enable_mandatory_crossing_avoidance(native_inventory,monkeypatch):
    from prototypes.graphhopper11.isolated_app import PolicyRefused
    bridge,_=native_inventory
    execute=Mock(side_effect=AssertionError('Unproven mandatory rule must refuse before Java'))
    monkeypatch.setattr(bridge,'_execute',execute)
    policy={'profile':'car','requirements':[{'category':'railway_crossings','enabled':True,'mode':'mandatory'}]}
    with pytest.raises(PolicyRefused):bridge.route('crossing',policy)
    execute.assert_not_called()


def test_every_read_is_bound_even_if_a_changed_file_is_restored(tmp_path,monkeypatch):
    snap=snapshot(tmp_path)
    read=source._read
    reads=[]
    def replaced(path):
        reads.append(True)
        return RAW.replace(b'v="level_crossing"',b'v="rail"') if len(reads)==2 else read(path)
    monkeypatch.setattr(source,'_read',replaced)
    with pytest.raises(source.SurfaceRefused,match='crossing_source_changed'):
        source_memberships(snap)


def test_running_validator_cannot_adopt_replaced_code(tmp_path,monkeypatch):
    from prototypes.graphhopper11 import crossing_association as crossing
    monkeypatch.setattr(crossing,'_LOADED_VERSION','0'*64)
    with pytest.raises(source.SurfaceRefused,match='crossing_validator_changed'):
        source_memberships(snapshot(tmp_path))


def test_changed_native_source_or_receipt_refuses(native_inventory,monkeypatch):
    bridge,native=native_inventory
    log=bridge.surface_context.log
    before=log.read_bytes()
    try:
        log.write_bytes(before+b'changed')
        with pytest.raises(source.SurfaceRefused,match='surface_import_unverified'):
            associate_inventory(bridge,native['surface_inventory'],native['surface_graph_edges'])
    finally:log.write_bytes(before)


def test_missing_observed_road_does_not_publish_partial_keys(native_inventory,monkeypatch):
    bridge,native=native_inventory
    context=bridge.surface_context
    from prototypes.graphhopper11 import crossing_association as crossing
    memberships=source_memberships(context.snapshot)
    memberships[0]['road_way_ids'].append(999)  # Simulated extra unobserved source arm.
    monkeypatch.setattr(crossing,'source_memberships',lambda *_:copy.deepcopy(memberships))
    report=associate_inventory(bridge,native['surface_inventory'],native['surface_graph_edges'])
    road=report['crossings'][0]
    assert road['status']=='UNVERIFIED' and road['reason']=='crossing_imported_road_membership_missing'
    assert not road['directed_edge_keys'] and not report['routing_allowed']


def test_unprimed_or_relabelled_inventory_cannot_become_fresh_proof(native_inventory,monkeypatch):
    bridge,native=native_inventory
    monkeypatch.setattr(bridge,'_surface_inventory_identity',None)
    with pytest.raises(source.SurfaceRefused,match='crossing_native_inventory_unprimed'):
        associate_inventory(bridge,native['surface_inventory'],native['surface_graph_edges'])
    monkeypatch.setattr(bridge,'_surface_inventory_identity','0'*64)
    with pytest.raises(source.SurfaceRefused,match='crossing_native_inventory_changed'):
        associate_inventory(bridge,native['surface_inventory'],native['surface_graph_edges'])


def test_changed_graph_refuses_existing_association(native_inventory):
    from pathlib import Path
    from prototypes.graphhopper11.isolated_app import Refused
    bridge,native=native_inventory
    path=Path(bridge.manifest['paths']['graph'])/'properties'
    before=path.read_bytes()
    try:
        path.write_bytes(before+b'changed')
        with pytest.raises(Refused,match='graph_changed'):
            associate_inventory(bridge,native['surface_inventory'],native['surface_graph_edges'])
    finally:path.write_bytes(before)


def test_copied_observations_must_match_retained_native_digest(native_inventory,monkeypatch):
    bridge,native=native_inventory
    context=bridge.surface_context
    inventory,blocked,digest=context.inventory(native['surface_inventory'],native['surface_graph_edges'])
    inventory=copy.deepcopy(inventory)
    inventory[0]['surface']='MISSING'
    monkeypatch.setattr(context,'inventory',lambda *_:(inventory,blocked,digest))
    with pytest.raises(source.SurfaceRefused,match='crossing_native_inventory_changed'):
        associate_inventory(bridge,native['surface_inventory'],native['surface_graph_edges'])


def test_other_graph_or_source_context_cannot_be_attached_to_current_bridge(native_inventory,monkeypatch):
    from dataclasses import replace
    bridge,native=native_inventory
    context=bridge.surface_context
    with monkeypatch.context() as changed:
        changed.setattr(context,'graph_version','0'*64)
        with pytest.raises(source.SurfaceRefused,match='crossing_context_binding'):
            associate_inventory(bridge,native['surface_inventory'],native['surface_graph_edges'])
    with monkeypatch.context() as changed:
        changed.setattr(context,'snapshot',replace(context.snapshot,source_version='0'*64))
        with pytest.raises(source.SurfaceRefused,match='crossing_context_binding'):
            associate_inventory(bridge,native['surface_inventory'],native['surface_graph_edges'])


@pytest.fixture(scope='module')
def crossing_preview(tmp_path_factory):
    jar=os.environ.get('GH11_PROTOTYPE_JAR')
    if not jar:pytest.skip('Pinned local GH11 JAR not supplied')
    from prototypes.graphhopper11.surface_routing import prepare_observed_import
    import xml.etree.ElementTree as ET
    raw=RAW.replace(b'</osm>',b'''<node id="41" lat="0.005" lon="0.01"/><node id="42" lat="0.0051" lon="0.01"/>
    <node id="43" lat="-0.005" lon="0.01"/><node id="44" lat="-0.0051" lon="0.01"/>
    <way id="15"><nd ref="1"/><nd ref="41"/><nd ref="2"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
    <way id="16"><nd ref="41"/><nd ref="42"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
    <way id="17"><nd ref="1"/><nd ref="43"/><nd ref="2"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
    <way id="18"><nd ref="43"/><nd ref="44"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way></osm>''')
    tree=ET.fromstring(raw)
    tree[:]=sorted(tree,key=lambda e:({'node':0,'way':1,'relation':2}[e.tag],int(e.attrib['id'])))
    raw=ET.tostring(tree)
    primer={'id':'inventory','points':[[0,0],[0,.02]],'max_snap_distance_m':1,'no_unpaved':True}
    base=dict(primer,id='crossing_primary',no_railway_crossings=True)
    cases=[primer,base,dict(base,id='crossing_alternatives',alternatives=True),
           dict(base,id='crossing_via',points=[[0,0],[.003,.01],[0,.02]],stop_preview_mode='continuous_no_turn_reset',alternatives=True,whole_journey_alternatives=True),
           dict(base,id='crossing_partial',points=[[.0006,.002],[.0006,.018]]),
           dict(base,id='crossing_reverse',points=[[0,.02],[0,0]]),
           dict(base,id='crossing_no_route',points=[[0,0],[0,.01]]),
           dict(base,id='crossing_two',alternatives=True,blocked_associations=['bypass15'],block_both_directions=True),
           dict(base,id='crossing_one',alternatives=True,blocked_associations=['bypass15','bypass17'],block_both_directions=True),
           dict(base,id='crossing_zero',alternatives=True,blocked_associations=['bypass11','bypass15','bypass17'],block_both_directions=True)]
    associations=[{'id':'road','points':[[0,0],[0,.01],[0,.02]],'expected_osm_way_ids':[10],'max_snap_distance_m':1}]
    associations += [{'id':f'bypass{way}','points':[[0,0],[lat,.01],[0,.02]],'expected_osm_way_ids':[way],'max_snap_distance_m':1}
                     for way,lat in ((11,.003),(15,.005),(17,-.005))]
    return prepare_observed_import(jar,tmp_path_factory.mktemp('crossing-preview'),raw,
        {'cases':cases,'associations':associations,'crossing_inventory_case':'inventory'})


def crossing_policy():
    return {'profile':'car','requirements':[{'category':'railway_crossings','enabled':True,'mode':'mandatory'}]}


@pytest.mark.parametrize('case',['crossing_primary','crossing_alternatives','crossing_via','crossing_reverse','crossing_partial'])
def test_registered_crossing_exclusion_validates_every_candidate_and_leg(crossing_preview,case):
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge
    bridge=LocalJavaBridge(crossing_preview)
    result=bridge.route(case,crossing_policy())
    assert result['policy_report']['rules'][0]['state']=='COMPILED'
    assert result['selected_settings']['no_railway_crossings'] is True
    keys={key for row in bridge._crossing_report['crossings'] for key in row['directed_edge_keys']}
    assert keys and set(result['blocked_edge_keys'])>=keys
    for row in result['candidates']:
        assert not keys.intersection(row['directed_edge_keys'])
        assert row['source_crossing_evidence']['status']=='BOUNDED_MAPPED_CROSSING_KEYS_EXCLUDED'
        assert row['source_crossing_evidence']['hazard_coverage']=='UNVERIFIED'
        assert not row['navigation_allowed']
        if case=='crossing_via':assert len(row['waypoint_indices'])==3
    assert not result['navigation_allowed']


@pytest.mark.parametrize('case,count',[('crossing_alternatives',3),('crossing_two',2),('crossing_one',1)])
def test_crossing_three_two_one_candidates_are_independently_validated(crossing_preview,case,count):
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge
    result=LocalJavaBridge(crossing_preview).route(case,crossing_policy())
    assert len(result['candidates'])==count
    assert all(row['forbidden_traversals']==0 for row in result['candidates'])


@pytest.mark.parametrize('case',['crossing_zero','crossing_no_route'])
def test_crossing_refusals_do_not_relax_the_rule(crossing_preview,case):
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge,Refused
    with pytest.raises(Refused):LocalJavaBridge(crossing_preview).route(case,crossing_policy())


def test_crossing_cache_is_revalidated_without_an_engine_fallback(crossing_preview,monkeypatch):
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge,Refused
    bridge=LocalJavaBridge(crossing_preview)
    bridge.route('crossing_alternatives',crossing_policy())
    binding=bridge.binding('crossing_alternatives',crossing_policy())
    expires,raw=bridge.cache[binding]
    raw['cases'][0]['blocked_edge_keys']=[]
    bridge.cache[binding]=(expires,raw)
    execute=Mock(side_effect=AssertionError('Corrupt proof cannot trigger fallback'))
    monkeypatch.setattr(bridge,'_execute',execute)
    with pytest.raises(Refused,match='cached_evidence_refused'):bridge.route('crossing_alternatives',crossing_policy())
    execute.assert_not_called()


def test_last_candidate_cannot_hide_a_forbidden_crossing(crossing_preview,monkeypatch):
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge,Refused
    bridge=LocalJavaBridge(crossing_preview)
    primer=copy.deepcopy(bridge.cache[bridge.binding('inventory')][1]['cases'][0]['candidates'][0])
    execute=bridge._execute
    def bypassed(*args):
        report=execute(*args)
        report['cases'][0]['candidates'][-1]=copy.deepcopy(primer)
        return report
    monkeypatch.setattr(bridge,'_execute',bypassed)
    with pytest.raises(Refused,match='trace_or_exclusion_violation'):
        bridge.route('crossing_alternatives',crossing_policy(),force_refresh=True)
    assert bridge.binding('crossing_alternatives',crossing_policy()) not in bridge.cache


@pytest.mark.parametrize('plan_kind',['primary','via','stop'])
def test_full_settings_reroute_and_saved_restore_keep_crossing_policy(crossing_preview,plan_kind):
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge
    from prototypes.graphhopper11.app_request_bridge import RegisteredAppRequestBridge
    bridge=LocalJavaBridge(crossing_preview);adapter=RegisteredAppRequestBridge(bridge)
    body={'start':'0,0','end':'0,0.02','routing_mode':'auto','vehicle_type':'petrol_diesel',
          'avoid_caz':False,'avoidance_mode':'preference','avoidance_requirements':crossing_policy()['requirements'],
          'via_points':[],'stops':[],'optimize_stop_order':False,'round_trip':False,'departure_time':None}
    case='crossing_primary' if plan_kind=='primary' else 'crossing_via'
    if plan_kind!='primary':
        visit=dict(lat=.003,lon=.01,type=plan_kind,name='Synthetic crossing bypass',provenance='coordinates',original_index=0)
        if plan_kind=='stop':visit['duration']=0
        body['via_points' if plan_kind=='via' else 'stops']=[visit]
    versions={key:crossing_preview[key] for key in ('graph_version','source_version','policy_version')}
    first=adapter.calculate(case,body,versions)
    restored=adapter.restore(first['plan_reference'])
    reroute=adapter.calculate(case,dict(body,is_reroute=True,force_refresh=True),versions)
    assert restored['plan_reference']==first['plan_reference']
    assert reroute['request_binding']!=first['request_binding']
    for result in (first,restored,reroute):
        assert result['app_request_context']['app_request']['avoidance_requirements']==body['avoidance_requirements']
        assert not result['app_preview']['navigation_allowed']
        assert all(row['gh11_evidence']['source_crossing_evidence']['status']=='BOUNDED_MAPPED_CROSSING_KEYS_EXCLUDED' for row in result['app_preview']['routes'])


@pytest.mark.parametrize('primer',['missing','crossing_primary',None])
def test_invalid_inventory_registry_refuses_before_any_engine(crossing_preview,tmp_path,monkeypatch,primer):
    import json
    from pathlib import Path
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge,Refused,build_manifest
    registry=json.loads(Path(crossing_preview['paths']['registry']).read_text())
    registry['crossing_inventory_case']=primer
    path=tmp_path/'registry.json';path.write_text(json.dumps(registry))
    manifest=build_manifest(**{key:crossing_preview['paths'][key] for key in ('jar','graph','source','config')},registry=path)
    execute=Mock(side_effect=AssertionError('Invalid registry must not invoke Java'))
    monkeypatch.setattr(LocalJavaBridge,'_execute',execute)
    with pytest.raises(Refused,match='crossing_inventory_case_required'):LocalJavaBridge(manifest)
    execute.assert_not_called()


def test_ambiguous_association_prevents_crossing_service_start(crossing_preview,monkeypatch):
    from prototypes.graphhopper11 import crossing_association as crossing
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge,Refused
    associate=crossing.associate_inventory
    def unknown(*args):
        report=associate(*args);report['crossings'][0]['status']='UNVERIFIED';return report
    monkeypatch.setattr(crossing,'associate_inventory',unknown)
    with pytest.raises(Refused,match='crossing_association_unverified'):LocalJavaBridge(crossing_preview)


@pytest.mark.skipif(os.environ.get('GH11_BROWSER_ACCEPTANCE')!='1',reason='Explicit isolated Chromium acceptance not requested')
def test_real_chromium_registered_crossing_exclusion_and_restore(crossing_preview,monkeypatch):
    from prototypes.graphhopper11.isolated_app import create_app
    from test_gh11_isolated_app import _run_real_browser
    app=create_app(crossing_preview,password='f'*64)
    _run_real_browser(app,monkeypatch,'browser-crossing-acceptance.cjs',
        'PASS_ISOLATED_CROSSING_HTTP',{'execute':2,'validate':2})


def test_native_postcheck_refuses_crossing_even_without_exclusion_weighting(crossing_preview,tmp_path):
    import json,subprocess
    from pathlib import Path
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge
    bridge=LocalJavaBridge(crossing_preview)
    keys=sorted({key for row in bridge._crossing_report['crossings'] for key in row['directed_edge_keys']})
    key_file=tmp_path/'keys.json';key_file.write_text(json.dumps(keys))
    harness=tmp_path/'CrossingPostcheck.java'
    harness.write_text(r'''import com.graphhopper.*;
import com.graphhopper.jackson.Jackson;
import com.graphhopper.routing.weighting.Weighting;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.dataformat.yaml.YAMLFactory;
import java.io.File;
import java.net.URLClassLoader;
import java.lang.reflect.*;
import java.util.*;
public class CrossingPostcheck {
 public static void main(String[] args) throws Exception {
  var compiler=javax.tools.ToolProvider.getSystemJavaCompiler();
  if(compiler==null || compiler.run(null,null,null,"-classpath",args[0],"-d",args[4],args[3])!=0)
   throw new IllegalStateException("checker compilation failed");
  try(var loader=new URLClassLoader(new java.net.URL[]{new File(args[4]).toURI().toURL()},CrossingPostcheck.class.getClassLoader())) {
   var checker=Class.forName("ReadOnlyRouteRegression",true,loader);
   var validate=checker.getDeclaredMethod("validate",GraphHopper.class,ResponsePath.class,boolean.class,boolean.class,boolean.class,Set.class,Set.class,Weighting.class);
   validate.setAccessible(true);
   Set<Integer> blocked=new TreeSet<>();
   for(var key:new ObjectMapper().readTree(new File(args[5])))blocked.add(key.intValue());
   var tree=new ObjectMapper(new YAMLFactory()).readTree(new File(args[1]));
   var config=Jackson.newObjectMapper().treeToValue(tree.get("graphhopper"),GraphHopperConfig.class);
   config.putObject("graph.location",args[2]).putObject("datareader.file","");
   var hopper=new GraphHopper();
   try {
    hopper.init(config).setAllowWrites(false);
    if(!hopper.load())throw new IllegalStateException("fixture required");
    int refused=0;
    for(int reverse=0;reverse<2;reverse++) {
     var request=new GHRequest().setProfile("car").setPathDetails(List.of("edge_key"))
      .putHint("ch.disable",true).putHint("lm.disable",true).putHint("way_point_max_distance",0);
     request.addPoint(new com.graphhopper.util.shapes.GHPoint(0,reverse==0?0:.02));
     request.addPoint(new com.graphhopper.util.shapes.GHPoint(0,reverse==0?.02:0));
     var response=hopper.route(request);
     if(response.hasErrors())throw new IllegalStateException("baseline failed");
     var path=response.getBest();var weighting=hopper.createWeighting(hopper.getProfile("car"),request.getHints());
     validate.invoke(null,hopper,path,false,false,false,null,Set.of(),weighting);
     try {validate.invoke(null,hopper,path,false,false,false,null,blocked,weighting);}
     catch(InvocationTargetException error) {
      if(!"mandatory directed exclusion violated".equals(error.getCause().getMessage()))throw error;
      refused++;continue;
     }
     throw new IllegalStateException("crossing path accepted");
    }
    if(refused!=2)throw new IllegalStateException("both directions required");
    System.out.println("PASS_CROSSING_NATIVE_POSTCHECK directions=2 navigation=DISABLED");
   }finally{hopper.close();}
  }
 }
}''')
    result=subprocess.run(['java','-Xmx512m','--class-path',crossing_preview['paths']['jar'],str(harness),
        crossing_preview['paths']['jar'],crossing_preview['paths']['config'],crossing_preview['paths']['graph'],
        str(Path(__file__).resolve().parents[1]/'prototypes/graphhopper11/ReadOnlyRouteRegression.java'),str(tmp_path),str(key_file)],
        text=True,capture_output=True,timeout=90)
    assert result.returncode==0,result.stdout+result.stderr
    assert 'PASS_CROSSING_NATIVE_POSTCHECK directions=2 navigation=DISABLED' in result.stdout


def test_simple_closed_road_preserves_crossing_membership(tmp_path):
    raw = RAW.replace(b'<nd ref="1"/><nd ref="3"/><nd ref="2"/>',
                      b'<nd ref="1"/><nd ref="3"/><nd ref="2"/><nd ref="1"/>', 1)
    assert source_memberships(snapshot(tmp_path, raw)) == source_memberships(snapshot(tmp_path))
    from prototypes.graphhopper11.surface_routing import source_geometry
    points = source_geometry(snapshot(tmp_path, raw))[10]
    assert len(points) == 4 and points[0] == points[-1]


@pytest.mark.parametrize('refs', [
    [1, 1], [1, 2, 1], [1, 3, 3, 2, 1],
    [1, 3, 1, 2], [1, 3, 2, 1, 1], [1],
])
def test_non_simple_or_degenerate_way_still_refuses(tmp_path, refs):
    replacement = b''.join(('<nd ref="%s"/>' % ref).encode() for ref in refs)
    raw = RAW.replace(b'<nd ref="1"/><nd ref="3"/><nd ref="2"/>', replacement, 1)
    with pytest.raises(source.SurfaceRefused, match='crossing_source_ways'):
        source_memberships(snapshot(tmp_path, raw))

@pytest.mark.parametrize('refs', [[1, 1], [1, 2, 1], [1, 3, 3, 2, 1], [1, 3, 1, 2], [1, 3, 2, 1, 1]])
def test_geometry_reader_rejects_non_simple_repeats(tmp_path, refs):
    from prototypes.graphhopper11.surface_routing import source_geometry
    replacement = b''.join(('<nd ref="%s"/>' % ref).encode() for ref in refs)
    raw = RAW.replace(b'<nd ref="1"/><nd ref="3"/><nd ref="2"/>', replacement, 1)
    with pytest.raises(source.SurfaceRefused, match='surface_source_geometry_unverified'):
        source_geometry(snapshot(tmp_path, raw))

@pytest.mark.parametrize('count,accepted', [(128, True), (129, False)])
def test_shared_source_way_ceiling(tmp_path, count, accepted):
    import xml.etree.ElementTree as ET
    from prototypes.graphhopper11.surface_routing import source_geometry, MAX_WAYS
    from prototypes.graphhopper11.crossing_association import MAX_WAYS as CROSSING_MAX_WAYS
    tree = ET.fromstring(RAW)
    for way in tree.findall('way'):
        tree.remove(way)
    for index in range(count):
        way = ET.SubElement(tree, 'way', id=str(1000 + index))
        ET.SubElement(way, 'nd', ref='1')
        ET.SubElement(way, 'nd', ref='2')
        ET.SubElement(way, 'tag', k='highway', v='service')
    snap = snapshot(tmp_path, ET.tostring(tree))
    assert MAX_WAYS == CROSSING_MAX_WAYS == 128
    if accepted:
        assert len(source_geometry(snap)) == count
        source_memberships(snap)
    else:
        with pytest.raises(source.SurfaceRefused):
            source_geometry(snap)
        with pytest.raises(source.SurfaceRefused):
            source_memberships(snap)
