"""Ordinary signal exclusions remain independent of camera capabilities."""
import copy
import hashlib
import json
import os
from pathlib import Path
from unittest.mock import Mock
import xml.etree.ElementTree as ET

import pytest

from test_gh11_camera_association import camera_source
from test_gh11_camera_preview import policy, rebind
from prototypes.graphhopper11 import signal_association as signals, surface_policy as source
from prototypes.graphhopper11.isolated_app import LocalJavaBridge, Refused, PolicyRefused, build_manifest


def signal_source():
    tree=ET.fromstring(camera_source())
    tree.remove(tree.find('./node[@id="92"]'))
    tree.remove(tree.find('./node[@id="94"]'))
    tree.find('./node[@id="93"]/tag[@k="highway"]').set('v','speed_camera')
    tree.extend(ET.fromstring('''<osm>
      <node id="55" lat="0" lon="0.006"><tag k="highway" v="traffic_signals"/></node>
      <node id="41" lat="0.005" lon="0.01"/><node id="42" lat="0.0051" lon="0.01"/>
      <node id="43" lat="-0.005" lon="0.01"/><node id="44" lat="-0.0051" lon="0.01"/>
      <way id="15"><nd ref="1"/><nd ref="41"/><nd ref="2"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
      <way id="16"><nd ref="41"/><nd ref="42"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
      <way id="17"><nd ref="1"/><nd ref="43"/><nd ref="2"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
      <way id="18"><nd ref="43"/><nd ref="44"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
    </osm>'''))
    way=tree.find('./way[@id="10"]');way.insert(2,ET.Element('nd',ref='55'))
    tree[:]=sorted(tree,key=lambda e:({'node':0,'way':1,'relation':2}[e.tag],int(e.get('id'))))
    return ET.tostring(tree)


def snapshot(tmp_path,raw):
    path=tmp_path/'source.osm';path.write_bytes(raw)
    return source.load_source(path,hashlib.sha256(raw).hexdigest())


def test_signal_source_topology_is_separate_from_enforcement_relations(tmp_path):
    rows=signals.source_signals(snapshot(tmp_path,signal_source()))
    assert len(rows)==1 and rows[0]['osm_node_id']==55
    assert rows[0]['status']=='SOURCE_SIGNAL_ON_SUPPORTED_ROADS' and rows[0]['road_way_ids']==[10]
    assert 'directed_edge_keys' not in rows[0]


@pytest.mark.parametrize('change',[
    lambda t:ET.SubElement(t.find('./node[@id="55"]'),'tag',k='direction',v='forward'),
    lambda t:ET.SubElement(t.find('./node[@id="55"]'),'tag',k='traffic_signals:direction',v='backward'),
    lambda t:ET.SubElement(t.find('./node[@id="55"]'),'tag',k='layer',v='1'),
    lambda t:ET.SubElement(t.find('./node[@id="55"]'),'tag',k='highway:conditional',v='traffic_signals @ (night)'),
    lambda t:ET.SubElement(t.find('./way[@id="10"]'),'tag',k='bridge',v='yes'),
    lambda t:ET.SubElement(t.find('./way[@id="10"]'),'tag',k='access:conditional',v='no @ (night)'),
    lambda t:t.find('./way[@id="10"]/nd[@ref="55"]').set('ref','51'),
    lambda t:ET.SubElement(t.find('./relation[@id="502"]'),'member',type='node',ref='55',role='device'),
])
def test_unsupported_signal_context_never_claims_supported_membership(tmp_path,change):
    tree=ET.fromstring(signal_source());change(tree)
    # The duplicate source reference is malformed and must refuse at parsing.
    try:rows=signals.source_signals(snapshot(tmp_path,ET.tostring(tree)))
    except source.SurfaceRefused:return
    assert len(rows)==1 and rows[0]['status']=='UNVERIFIED'


def test_missing_signal_and_stale_source_cannot_claim_avoidance(tmp_path):
    raw=signal_source();snap=snapshot(tmp_path,raw)
    snap._path.write_bytes(raw+b'\n')
    with pytest.raises(source.SurfaceRefused):signals.source_signals(snap)
    assert signals.source_signals(snapshot(tmp_path,raw.replace(b'v="traffic_signals"',b'v="stop"')))==[]


native=pytest.mark.skipif(not os.environ.get('GH11_PROTOTYPE_JAR'),reason='Pinned GH11 JAR required')


@pytest.fixture(scope='module')
def signal_preview(tmp_path_factory):
    if not os.environ.get('GH11_PROTOTYPE_JAR'):pytest.skip('Pinned GH11 JAR required')
    from prototypes.graphhopper11.surface_routing import prepare_observed_import
    primer={'id':'inventory','points':[[0,0],[0,.02]],'no_unpaved':True,'max_snap_distance_m':1}
    primary=dict(primer,id='signal_primary',no_traffic_lights=True)
    cases=[primer,primary,dict(primary,id='signal_reverse',points=[[0,.02],[0,0]]),
        dict(primary,id='signal_alternatives',alternatives=True),
        dict(primary,id='signal_two',alternatives=True,blocked_associations=['bypass15'],block_both_directions=True),
        dict(primary,id='signal_one',alternatives=True,blocked_associations=['bypass15','bypass17'],block_both_directions=True),
        dict(primary,id='signal_zero',alternatives=True,blocked_associations=['bypass11','bypass15','bypass17'],block_both_directions=True),
        dict(primary,id='signal_via',points=[[0,0],[.003,.01],[0,.02]],stop_preview_mode='continuous_no_turn_reset'),
        dict(primer,id='camera_only',no_speed_cameras=True),
        dict(primary,id='combined',no_speed_cameras=True,no_red_light_cameras=True,no_railway_crossings=True)]
    associations=[{'id':'road','points':[[0,0],[0,.01],[0,.02]],'expected_osm_way_ids':[10],'max_snap_distance_m':1}]
    associations += [{'id':f'bypass{w}','points':[[0,0],[lat,.01],[0,.02]],'expected_osm_way_ids':[w],'max_snap_distance_m':1} for w,lat in ((11,.003),(15,.005),(17,-.005))]
    return prepare_observed_import(os.environ['GH11_PROTOTYPE_JAR'],tmp_path_factory.mktemp('signal-preview'),signal_source(),
        {'cases':cases,'associations':associations,'signal_inventory_case':'inventory','camera_inventory_case':'inventory','crossing_inventory_case':'inventory'})


@native
@pytest.mark.parametrize('case,count',[('signal_primary',1),('signal_reverse',1),('signal_alternatives',3),('signal_two',2),('signal_one',1),('signal_via',1)])
def test_each_candidate_and_leg_excludes_signal_in_both_directions(signal_preview,case,count):
    bridge=LocalJavaBridge(signal_preview);result=bridge.route(case,policy('traffic_lights'))
    assert len(result['candidates'])==count
    keys={key for row in bridge._signal_report['signals'] for key in row['directed_edge_keys']}
    assert keys and keys=={key^1 for key in keys}
    for row in result['candidates']:
        assert row['source_signal_evidence']['status']=='BOUNDED_MAPPED_SIGNAL_KEYS_EXCLUDED'
        assert row['source_signal_evidence']['live_signal_state']=='UNVERIFIED'
        assert not keys.intersection(row['directed_edge_keys']) and row['forbidden_traversals']==0
        assert not row['navigation_allowed']
        if case=='signal_via':assert len(row['waypoint_indices'])==3
    assert result['policy_report']['rules'][0]['state']=='COMPILED'
    assert not result['navigation_allowed']


@native
def test_selected_signal_rule_refuses_when_all_bypasses_blocked(signal_preview):
    with pytest.raises(Refused):LocalJavaBridge(signal_preview).route('signal_zero',policy('traffic_lights'))


@native
def test_camera_rules_do_not_implicitly_enable_signal_and_combined_rules_compose(signal_preview):
    bridge=LocalJavaBridge(signal_preview)
    with pytest.raises(PolicyRefused):bridge.route('camera_only',policy('traffic_lights'))
    with pytest.raises(PolicyRefused):bridge.route('signal_primary',policy('red_light_cameras'))
    result=bridge.route('combined',policy('traffic_lights','speed_cameras','red_light_cameras','railway_crossings'))
    assert all(row['state']=='COMPILED' for row in result['policy_report']['rules'])
    for row in result['candidates']:
        assert row['source_camera_evidence']['excluded_categories']==['red_light_cameras','speed_cameras']
        assert row['source_crossing_evidence'] and row['source_signal_evidence']
        assert not set(result['blocked_edge_keys']).intersection(row['directed_edge_keys'])


@native
@pytest.mark.parametrize('fault',['flag','blocks','last_candidate'])
def test_corrupt_cached_signal_evidence_refuses_without_fallback(signal_preview,fault,monkeypatch):
    bridge=LocalJavaBridge(signal_preview);selected=policy('traffic_lights')
    bridge.route('signal_alternatives',selected)
    cached=bridge.cache[bridge.binding('signal_alternatives',selected)][1]['cases'][0]
    if fault=='flag':cached['no_traffic_lights']=False
    elif fault=='blocks':cached['blocked_edge_keys']=[]
    else:cached['candidates'][-1]=copy.deepcopy(bridge.cache[bridge.binding('inventory')][1]['cases'][0]['candidates'][0])
    execute=Mock(side_effect=AssertionError('No weak retry'));monkeypatch.setattr(bridge,'_execute',execute)
    with pytest.raises(Refused,match='cached_evidence_refused'):bridge.route('signal_alternatives',selected)
    execute.assert_not_called()


@native
@pytest.mark.parametrize('primer',['missing','signal_primary',None])
def test_invalid_signal_registration_refuses_before_java(signal_preview,tmp_path,monkeypatch,primer):
    registry=json.loads(Path(signal_preview['paths']['registry']).read_text());registry['signal_inventory_case']=primer
    # Remove other capabilities so this invalid signal registration is the first startup probe.
    registry['cases']=[c for c in registry['cases'] if c['id'] not in ('camera_only','combined')]
    path=tmp_path/'registry.json';path.write_text(json.dumps(registry))
    manifest=build_manifest(**{k:signal_preview['paths'][k] for k in ('jar','graph','source','config')},registry=path)
    execute=Mock(side_effect=AssertionError('No engine'));monkeypatch.setattr(LocalJavaBridge,'_execute',execute)
    with pytest.raises(Refused,match='signal_inventory_case_required'):LocalJavaBridge(manifest)
    execute.assert_not_called()


@native
@pytest.mark.parametrize('kind',['primary','via','stop'])
def test_signal_full_settings_restore_and_reroute_bindings(signal_preview,kind):
    from prototypes.graphhopper11.app_request_bridge import RegisteredAppRequestBridge
    adapter=RegisteredAppRequestBridge(LocalJavaBridge(signal_preview))
    body={'start':'0,0','end':'0,0.02','routing_mode':'auto','vehicle_type':'petrol_diesel','avoid_caz':False,
        'avoidance_mode':'preference','avoidance_requirements':policy('traffic_lights')['requirements'],
        'via_points':[],'stops':[],'optimize_stop_order':False,'round_trip':False,'departure_time':None}
    if kind!='primary':
        visit=dict(lat=.003,lon=.01,type=kind,name='Synthetic signal bypass',provenance='coordinates',original_index=0)
        if kind=='stop':visit['duration']=0
        body['via_points' if kind=='via' else 'stops']=[visit]
    versions={k:signal_preview[k] for k in ('graph_version','source_version','policy_version')}
    case='signal_primary' if kind=='primary' else 'signal_via'
    first=adapter.calculate(case,body,versions);restored=adapter.restore(first['plan_reference'])
    reroute=adapter.calculate(case,dict(body,is_reroute=True,force_refresh=True),versions)
    assert first['plan_reference']==restored['plan_reference']
    assert first['request_binding']!=reroute['request_binding']
    for result in (first,restored,reroute):
        assert result['app_request_context']['app_request']['avoidance_requirements']==body['avoidance_requirements']
        assert all(row['gh11_evidence']['source_signal_evidence'] for row in result['app_preview']['routes'])
        assert not result['navigation_allowed']


@native
@pytest.mark.parametrize('points',[[[0,.002],[0,.003]],[[0,.018],[0,.002]]])
def test_virtual_road_points_cannot_traverse_excluded_signal_edge(signal_preview,tmp_path,points):
    manifest=rebind(signal_preview,tmp_path,'signal_primary',points=points)
    bridge=LocalJavaBridge(manifest)
    with pytest.raises(Refused):bridge.route('signal_primary',policy('traffic_lights'))


@native
def test_signal_association_rejects_borrowed_and_unprimed_inventory(signal_preview):
    bridge=LocalJavaBridge(signal_preview);inventory,count=bridge._surface_observation
    changed=copy.deepcopy(inventory);changed.pop()
    with pytest.raises(source.SurfaceRefused):signals.associate_inventory(bridge,changed,count)
    bridge._surface_inventory_identity=None
    with pytest.raises(source.SurfaceRefused,match='signal_native_inventory_unprimed'):signals.associate_inventory(bridge,inventory,count)


@native
@pytest.mark.skipif(os.environ.get('GH11_BROWSER_ACCEPTANCE')!='1',reason='Explicit Chromium acceptance required')
def test_real_chromium_signal_policy_restore_and_storage(signal_preview,monkeypatch):
    from prototypes.graphhopper11.isolated_app import create_app
    from test_gh11_isolated_app import _run_real_browser
    _run_real_browser(create_app(signal_preview,password='f'*64),monkeypatch,'browser-signal-acceptance.cjs','PASS_ISOLATED_SIGNAL_HTTP',{'execute':2,'validate':2})


@native
def test_native_postcheck_rejects_signal_traversal_even_without_search_weighting(signal_preview,tmp_path):
    import subprocess
    bridge=LocalJavaBridge(signal_preview)
    keys=sorted({key for row in bridge._signal_report['signals'] for key in row['directed_edge_keys']})
    path=tmp_path/'keys.json';path.write_text(json.dumps(keys))
    harness=tmp_path/'SignalPostcheck.java'
    harness.write_text(r'''import com.graphhopper.*;
import com.graphhopper.jackson.Jackson;
import com.graphhopper.routing.weighting.Weighting;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.dataformat.yaml.YAMLFactory;
import java.io.File;
import java.net.URLClassLoader;
import java.lang.reflect.*;
import java.util.*;
public class SignalPostcheck {
 public static void main(String[] args) throws Exception {
  var compiler=javax.tools.ToolProvider.getSystemJavaCompiler();
  if(compiler==null || compiler.run(null,null,null,"-classpath",args[0],"-d",args[4],args[3])!=0)
   throw new IllegalStateException("checker compilation failed");
  try(var loader=new URLClassLoader(new java.net.URL[]{new File(args[4]).toURI().toURL()},SignalPostcheck.class.getClassLoader())) {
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
     throw new IllegalStateException("forbidden signal trajectory accepted");
    }
    if(refused!=2)throw new IllegalStateException("both directions required");
    System.out.println("PASS_SIGNAL_NATIVE_POSTCHECK refused=2 navigation=DISABLED");
   }finally{hopper.close();}
  }
 }
}''')
    run=subprocess.run(['java','-Xmx512m','--class-path',signal_preview['paths']['jar'],str(harness),
        signal_preview['paths']['jar'],signal_preview['paths']['config'],signal_preview['paths']['graph'],
        str(Path(__file__).resolve().parents[1]/'prototypes/graphhopper11/ReadOnlyRouteRegression.java'),str(tmp_path),str(path)],
        capture_output=True,text=True,timeout=90)
    assert run.returncode==0,run.stdout+run.stderr
    assert 'PASS_SIGNAL_NATIVE_POSTCHECK refused=2 navigation=DISABLED' in run.stdout


@native
def test_unverified_signal_observation_refuses_startup(signal_preview,monkeypatch):
    associate=signals.associate_inventory
    def unknown(*args):
        report=associate(*args);report['signals'].append({'status':'UNVERIFIED','directed_edge_keys':[]});return report
    monkeypatch.setattr(signals,'associate_inventory',unknown)
    with pytest.raises(Refused,match='signal_association_unverified'):LocalJavaBridge(signal_preview)


@native
def test_signal_opt_in_without_import_proof_refuses(signal_preview,tmp_path):
    manifest=rebind(signal_preview,tmp_path,'signal_primary',no_unpaved=False)
    with pytest.raises(Refused,match='signal_inventory_case_required'):LocalJavaBridge(manifest)


@native
def test_bad_final_fresh_candidate_refuses_before_cache_publication(signal_preview,monkeypatch):
    bridge=LocalJavaBridge(signal_preview);execute=bridge._execute
    baseline=copy.deepcopy(bridge.cache[bridge.binding('inventory')][1]['cases'][0]['candidates'][0])
    def bad(*args):
        report=execute(*args);report['cases'][0]['candidates'][-1]=baseline;return report
    monkeypatch.setattr(bridge,'_execute',bad)
    with pytest.raises(Refused,match='trace_or_exclusion_violation'):
        bridge.route('signal_alternatives',policy('traffic_lights'),force_refresh=True)
    assert bridge.binding('signal_alternatives',policy('traffic_lights')) not in bridge.cache


@native
def test_observed_signal_keys_do_not_block_parallel_or_colocated_bridge(signal_preview):
    bridge=LocalJavaBridge(signal_preview)
    inventory,_=bridge._surface_observation
    keys={key for row in bridge._signal_report['signals'] for key in row['directed_edge_keys']}
    road_keys={edge['edge_key'] for edge in inventory if edge['osm_way_id']==10}
    other_keys={edge['edge_key'] for edge in inventory if edge['osm_way_id'] in (13,14)}
    assert keys and other_keys
    assert all(key in road_keys or key^1 in road_keys for key in keys)
    assert not keys.intersection(other_keys|{key^1 for key in other_keys})
    assert bridge._signal_report['hazard_coverage']=='UNVERIFIED'
    assert not bridge._signal_report['routing_allowed']


def junction_source(kind='split',reverse=False):
    from test_gh11_crossing_association import RAW
    tree=ET.fromstring(RAW)
    ET.SubElement(tree.find('./node[@id="3"]'),'tag',k='highway',v='traffic_signals')
    road=tree.find('./way[@id="10"]');road.remove(road.find('./nd[@ref="2"]'))
    tree.extend(ET.fromstring('''<osm>
      <way id="19"><nd ref="3"/><nd ref="2"/><tag k="highway" v="primary"/><tag k="surface" v="asphalt"/></way>
    </osm>'''))
    if kind=='junction':
        tree.extend(ET.fromstring('''<osm>
          <node id="60" lat="-0.004" lon="0.01"/><node id="61" lat="0.004" lon="0.012"/>
          <way id="20"><nd ref="60"/><nd ref="3"/><nd ref="61"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
        </osm>'''))
    if reverse:
        for way in tree.findall('way'):
            refs=way.findall('nd');tags=way.findall('tag');way[:]=list(reversed(refs))+tags
    tree[:]=sorted(tree,key=lambda e:({'node':0,'way':1,'relation':2}[e.tag],int(e.get('id'))))
    return ET.tostring(tree)


@pytest.mark.parametrize('kind,expected',[('split',[10,19]),('junction',[10,19,20])])
@pytest.mark.parametrize('reverse',[False,True])
def test_source_signal_keeps_all_split_or_junction_road_memberships(tmp_path,kind,expected,reverse):
    rows=signals.source_signals(snapshot(tmp_path,junction_source(kind,reverse)))
    assert len(rows)==1 and rows[0]['status']=='SOURCE_SIGNAL_ON_SUPPORTED_ROADS'
    assert rows[0]['road_way_ids']==expected
    assert rows[0]['association_scope']=='all_source_road_memberships_at_signal_node'


@pytest.mark.parametrize('tag,value',[('bridge','yes'),('layer','1'),('access:conditional','no @ (night)'),('highway','future_road'),('highway','footway'),('junction','roundabout')])
def test_one_unsupported_junction_arm_prevents_partial_association(tmp_path,tag,value):
    tree=ET.fromstring(junction_source('junction'))
    arm=tree.find('./way[@id="20"]')
    old=arm.find(f'./tag[@k="{tag}"]')
    if old is None:ET.SubElement(arm,'tag',k=tag,v=value)
    else:old.set('v',value)
    rows=signals.source_signals(snapshot(tmp_path,ET.tostring(tree)))
    assert rows[0]['status']=='UNVERIFIED'


@pytest.fixture(scope='module',params=['split','junction'])
def junction_preview(request,tmp_path_factory):
    if not os.environ.get('GH11_PROTOTYPE_JAR'):pytest.skip('Pinned GH11 JAR required')
    from prototypes.graphhopper11.surface_routing import prepare_observed_import
    primer={'id':'inventory','points':[[0,0],[0,.02]],'no_unpaved':True,'max_snap_distance_m':1}
    primary=dict(primer,id='signal',no_traffic_lights=True)
    cases=[primer,primary,dict(primary,id='reverse',points=[[0,.02],[0,0]]),
        dict(primary,id='refusal',blocked_associations=['bypass'],block_both_directions=True)]
    associations=[{'id':'road','points':[[0,0],[0,.02]],'expected_osm_way_ids':[10,19],'max_snap_distance_m':1},
        {'id':'bypass','points':[[0,0],[.003,.01],[0,.02]],'expected_osm_way_ids':[11],'max_snap_distance_m':1}]
    if request.param=='junction':
        cases += [dict(primer,id='junction_inventory',points=[[-.004,.01],[.004,.012]]),
            dict(primary,id='junction_crossing',points=[[-.004,.01],[.004,.012]])]
        associations.append({'id':'crossroad','points':[[-.004,.01],[.004,.012]],'expected_osm_way_ids':[20],'max_snap_distance_m':1})
    manifest=prepare_observed_import(os.environ['GH11_PROTOTYPE_JAR'],tmp_path_factory.mktemp('signal-'+request.param),junction_source(request.param),
        {'cases':cases,'associations':associations,'signal_inventory_case':'inventory'})
    return manifest,request.param


@native
def test_actual_import_blocks_every_observed_signal_road_and_preserves_other_roads(junction_preview):
    manifest,kind=junction_preview;bridge=LocalJavaBridge(manifest)
    inventory,_=bridge._surface_observation
    report=bridge._signal_report;row=report['signals'][0]
    expected={10,19,20} if kind=='junction' else {10,19}
    assert set(row['road_way_ids'])==expected
    keys=set(row['directed_edge_keys'])
    ways={edge['edge_key']:edge['osm_way_id'] for edge in inventory}
    assert keys and keys=={key^1 for key in keys}
    assert {ways[key] if key in ways else ways[key^1] for key in keys}==expected
    others={key for key,way in ways.items() if way in (11,13,14)}
    assert others and not keys.intersection(others|{key^1 for key in others})
    for case in ('signal','reverse'):
        baseline=bridge.route('inventory')['candidates'][0]
        assert keys.intersection(baseline['directed_edge_keys'])
        result=bridge.route(case,policy('traffic_lights'))
        for candidate in result['candidates']:
            assert not keys.intersection(candidate['directed_edge_keys'])
            assert candidate['forbidden_traversals']==0 and not candidate['navigation_allowed']
    with pytest.raises(Refused):bridge.route('refusal',policy('traffic_lights'))


@native
def test_junction_second_road_traversal_cannot_bypass_signal_exclusion(junction_preview):
    manifest,kind=junction_preview
    if kind!='junction':pytest.skip('Crossroad exists only in junction fixture')
    bridge=LocalJavaBridge(manifest)
    baseline=bridge.route('junction_inventory')['candidates'][0]
    keys={k for row in bridge._signal_report['signals'] for k in row['directed_edge_keys']}
    assert keys.intersection(baseline['directed_edge_keys'])
    with pytest.raises(Refused):bridge.route('junction_crossing',policy('traffic_lights'))


@native
def test_missing_one_junction_membership_refuses_the_entire_proof(junction_preview,monkeypatch):
    manifest,_=junction_preview;bridge=LocalJavaBridge(manifest)
    context=bridge.surface_context;original=context.inventory
    def missing(*args):
        inventory,blocks,digest=original(*args)
        # Keep the originally bound digest: equality alone cannot certify membership.
        return {k:v for k,v in inventory.items() if v['osm_way_id']!=19},blocks,digest
    monkeypatch.setattr(context,'inventory',missing)
    inventory,count=bridge._surface_observation
    with pytest.raises(source.SurfaceRefused):signals.associate_inventory(bridge,inventory,count)


@pytest.mark.parametrize('key',['highway:conditional','proposed:highway','disused:highway'])
def test_namespaced_only_junction_arm_cannot_be_silently_omitted(tmp_path,key):
    tree=ET.fromstring(junction_source('junction'))
    arm=tree.find('./way[@id="20"]');arm.find('./tag[@k="highway"]').set('k',key)
    row=signals.source_signals(snapshot(tmp_path,ET.tostring(tree)))[0]
    assert row['road_way_ids']==[10,19,20]
    assert row['status']=='UNVERIFIED'
