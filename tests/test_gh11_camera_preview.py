"""Real native directional camera exclusions in registered previews only."""
import copy
import json
import os
from pathlib import Path
from unittest.mock import Mock
import xml.etree.ElementTree as ET

import pytest

from test_gh11_camera_association import camera_source
from prototypes.graphhopper11.isolated_app import LocalJavaBridge, Refused, PolicyRefused, build_manifest

pytestmark=pytest.mark.skipif(not os.environ.get('GH11_PROTOTYPE_JAR'),reason='Pinned local GH11 runtime not supplied')


def policy(*categories):
    return {'profile':'car','requirements':[{'category':category,'enabled':True,'mode':'mandatory'} for category in categories]}


@pytest.fixture(scope='module')
def camera_preview(tmp_path_factory):
    from prototypes.graphhopper11.surface_routing import prepare_observed_import
    tree=ET.fromstring(camera_source())
    tree.remove(tree.find('./relation[@id="501"]'))
    tree.remove(tree.find('./node[@id="92"]'))
    tree.find('./relation[@id="502"]/member[@role="from"]').set('ref','52')
    tree.find('./relation[@id="502"]/member[@role="to"]').set('ref','51')
    tree.extend(ET.fromstring('''<osm>
    <node id="41" lat="0.005" lon="0.01"/><node id="42" lat="0.0051" lon="0.01"/>
    <node id="43" lat="-0.005" lon="0.01"/><node id="44" lat="-0.0051" lon="0.01"/>
    <way id="15"><nd ref="1"/><nd ref="41"/><nd ref="2"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
    <way id="16"><nd ref="41"/><nd ref="42"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
    <way id="17"><nd ref="1"/><nd ref="43"/><nd ref="2"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
    <way id="18"><nd ref="43"/><nd ref="44"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way></osm>'''))
    tree[:]=sorted(tree,key=lambda e:({'node':0,'way':1,'relation':2}[e.tag],int(e.get('id'))))
    primer={'id':'inventory','points':[[0,0],[0,.02]],'no_unpaved':True,'max_snap_distance_m':1}
    speed=dict(primer,id='speed_primary',no_speed_cameras=True)
    cases=[primer,speed,dict(speed,id='speed_reverse',points=[[0,.02],[0,0]]),
           dict(speed,id='speed_alternatives',alternatives=True),
           dict(primer,id='red_primary',points=[[0,.02],[0,0]],no_red_light_cameras=True),
           dict(speed,id='both_primary',no_red_light_cameras=True),
           dict(speed,id='speed_via',points=[[0,0],[.003,.01],[0,.02]],alternatives=True,
                whole_journey_alternatives=True,stop_preview_mode='continuous_no_turn_reset'),
           dict(speed,id='speed_two',alternatives=True,blocked_associations=['bypass15'],block_both_directions=True),
           dict(speed,id='speed_one',alternatives=True,blocked_associations=['bypass15','bypass17'],block_both_directions=True),
           dict(speed,id='speed_zero',alternatives=True,blocked_associations=['bypass11','bypass15','bypass17'],block_both_directions=True)]
    associations=[{'id':'road','points':[[0,0],[0,.01],[0,.02]],'expected_osm_way_ids':[10],'max_snap_distance_m':1}]
    associations += [{'id':f'bypass{way}','points':[[0,0],[lat,.01],[0,.02]],'expected_osm_way_ids':[way],'max_snap_distance_m':1}
                     for way,lat in ((11,.003),(15,.005),(17,-.005))]
    return prepare_observed_import(os.environ['GH11_PROTOTYPE_JAR'],tmp_path_factory.mktemp('camera-preview'),ET.tostring(tree),
        {'cases':cases,'associations':associations,'camera_inventory_case':'inventory'})


def rebind(manifest,tmp_path,case_id,**changes):
    registry=json.loads(Path(manifest['paths']['registry']).read_text())
    for case in registry['cases']:
        if case['id']==case_id:case.update(changes)
    path=tmp_path/'registry.json';path.write_text(json.dumps(registry))
    return build_manifest(**{key:manifest['paths'][key] for key in ('jar','graph','source','config')},registry=path)


@pytest.mark.parametrize('case,categories',[
    ('speed_primary',('speed_cameras',)),('speed_alternatives',('speed_cameras',)),
    ('speed_reverse',('speed_cameras',)),('red_primary',('red_light_cameras',)),
    ('both_primary',('speed_cameras','red_light_cameras')),('speed_via',('speed_cameras',))])
def test_every_candidate_and_complete_leg_obeys_selected_camera_categories(camera_preview,case,categories):
    bridge=LocalJavaBridge(camera_preview)
    result=bridge.route(case,policy(*categories))
    assert all(rule['state']=='COMPILED' for rule in result['policy_report']['rules'])
    for row in result['candidates']:
        evidence=row['source_camera_evidence']
        assert evidence['status']=='BOUNDED_MAPPED_CAMERA_KEYS_EXCLUDED'
        assert evidence['excluded_categories']==sorted(categories)
        assert not set(evidence['excluded_directed_edge_keys']).intersection(row['directed_edge_keys'])
        assert evidence['signal_nodes_without_red_light_relation']==[94]
        assert evidence['hazard_coverage']=='UNVERIFIED'
        assert not row['navigation_allowed']
        if case=='speed_via':assert len(row['waypoint_indices'])==3
    assert not result['navigation_allowed']


def test_opposite_speed_direction_remains_usable_and_red_light_is_independent(camera_preview):
    bridge=LocalJavaBridge(camera_preview)
    baseline=bridge.route('inventory')['candidates'][0]
    rows=bridge._camera_report['observations']
    speed=next(row['candidate_directed_edge_keys'] for row in rows if row['category']=='speed_cameras')
    red=next(row['candidate_directed_edge_keys'] for row in rows if row['category']=='red_light_cameras')
    assert set(speed)=={key^1 for key in red}
    assert set(speed)<=set(baseline['directed_edge_keys'])
    reverse=bridge.route('speed_reverse',policy('speed_cameras'))
    assert set(red)<=set(reverse['candidates'][0]['directed_edge_keys'])
    excluded=bridge.route('red_primary',policy('red_light_cameras'))
    assert not set(red).intersection(excluded['candidates'][0]['directed_edge_keys'])
    with pytest.raises(PolicyRefused):bridge.route('speed_primary',policy('red_light_cameras'))
    with pytest.raises(PolicyRefused):bridge.route('red_primary',policy('speed_cameras'))


@pytest.mark.parametrize('case,count',[('speed_alternatives',3),('speed_two',2),('speed_one',1)])
def test_three_two_one_compliant_alternatives(camera_preview,case,count):
    result=LocalJavaBridge(camera_preview).route(case,policy('speed_cameras'))
    assert len(result['candidates'])==count
    assert all(row['forbidden_traversals']==0 for row in result['candidates'])


def test_zero_compliant_routes_refuses_without_relaxing_direction(camera_preview):
    with pytest.raises(Refused):LocalJavaBridge(camera_preview).route('speed_zero',policy('speed_cameras'))


@pytest.mark.parametrize('case,points,allowed',[
    ('speed_primary',[[0,.018],[0,.002]],True),
    ('speed_primary',[[0,.002],[0,.003]],True),
    ('speed_primary',[[0,0],[0,.01]],True),
    ('speed_zero',[[0,.002],[0,.003]],False),
    ('both_primary',[[0,.002],[0,.003]],False)])
def test_virtual_opposite_direction_and_conservative_blocked_intervals(camera_preview,tmp_path,case,points,allowed):
    manifest=rebind(camera_preview,tmp_path,case,points=points)
    bridge=LocalJavaBridge(manifest)
    if allowed:
        result=bridge.route(case,policy('speed_cameras'))
        assert all(not set(row['source_camera_evidence']['excluded_directed_edge_keys']).intersection(row['directed_edge_keys']) for row in result['candidates'])
    else:
        selected=policy('speed_cameras','red_light_cameras') if case=='both_primary' else policy('speed_cameras')
        with pytest.raises(Refused):bridge.route(case,selected)


@pytest.mark.parametrize('fault',['blocks','final_candidate','flag'])
def test_corrupt_cached_camera_evidence_never_falls_back(camera_preview,monkeypatch,fault):
    bridge=LocalJavaBridge(camera_preview)
    bridge.route('speed_alternatives',policy('speed_cameras'))
    binding=bridge.binding('speed_alternatives',policy('speed_cameras'))
    expires,raw=bridge.cache[binding]
    if fault=='blocks':raw['cases'][0]['blocked_edge_keys']=[]
    elif fault=='flag':raw['cases'][0]['no_speed_cameras']=False
    else:
        primer=bridge.cache[bridge.binding('inventory')][1]['cases'][0]['candidates'][0]
        raw['cases'][0]['candidates'][-1]=copy.deepcopy(primer)
    bridge.cache[binding]=(expires,raw)
    execute=Mock(side_effect=AssertionError('Bad cached proof must not cause fallback'))
    monkeypatch.setattr(bridge,'_execute',execute)
    with pytest.raises(Refused,match='cached_evidence_refused'):bridge.route('speed_alternatives',policy('speed_cameras'))
    execute.assert_not_called()


@pytest.mark.parametrize('category',['other_cameras','traffic_lights'])
def test_other_cameras_and_ordinary_signal_avoidance_are_not_implicitly_enabled(camera_preview,monkeypatch,category):
    bridge=LocalJavaBridge(camera_preview)
    execute=Mock(side_effect=AssertionError('Unsupported mandatory category must refuse'))
    monkeypatch.setattr(bridge,'_execute',execute)
    with pytest.raises(PolicyRefused):bridge.route('speed_primary',policy(category))
    execute.assert_not_called()


@pytest.mark.parametrize('plan_kind',['primary','via','stop'])
def test_selected_camera_settings_survive_reroute_and_saved_restore(camera_preview,plan_kind):
    from prototypes.graphhopper11.app_request_bridge import RegisteredAppRequestBridge
    bridge=LocalJavaBridge(camera_preview);adapter=RegisteredAppRequestBridge(bridge)
    case='speed_primary' if plan_kind=='primary' else 'speed_via'
    body={'start':'0,0','end':'0,0.02','routing_mode':'auto','vehicle_type':'petrol_diesel','avoid_caz':False,
          'avoidance_mode':'preference','avoidance_requirements':policy('speed_cameras')['requirements'],
          'via_points':[],'stops':[],'optimize_stop_order':False,'round_trip':False,'departure_time':None}
    if plan_kind!='primary':
        visit=dict(lat=.003,lon=.01,type=plan_kind,name='Synthetic camera bypass',provenance='coordinates',original_index=0)
        if plan_kind=='stop':visit['duration']=0
        body['via_points' if plan_kind=='via' else 'stops']=[visit]
    versions={key:camera_preview[key] for key in ('graph_version','source_version','policy_version')}
    first=adapter.calculate(case,body,versions)
    restored=adapter.restore(first['plan_reference'])
    reroute=adapter.calculate(case,dict(body,is_reroute=True,force_refresh=True),versions)
    assert restored['plan_reference']==first['plan_reference']
    assert reroute['request_binding']!=first['request_binding']
    for result in (first,restored,reroute):
        assert result['app_request_context']['app_request']['avoidance_requirements']==body['avoidance_requirements']
        assert all(row['gh11_evidence']['source_camera_evidence']['excluded_categories']==['speed_cameras'] for row in result['app_preview']['routes'])
        assert not result['app_preview']['navigation_allowed']


@pytest.mark.parametrize('primer',['missing','speed_primary',None])
def test_invalid_inventory_registration_refuses_before_engine(camera_preview,tmp_path,monkeypatch,primer):
    registry=json.loads(Path(camera_preview['paths']['registry']).read_text());registry['camera_inventory_case']=primer
    path=tmp_path/'registry.json';path.write_text(json.dumps(registry))
    manifest=build_manifest(**{key:camera_preview['paths'][key] for key in ('jar','graph','source','config')},registry=path)
    execute=Mock(side_effect=AssertionError('Invalid startup must not route'))
    monkeypatch.setattr(LocalJavaBridge,'_execute',execute)
    with pytest.raises(Refused,match='camera_inventory_case_required'):LocalJavaBridge(manifest)
    execute.assert_not_called()


def test_unknown_camera_observation_refuses_startup(camera_preview,monkeypatch):
    from prototypes.graphhopper11 import camera_association as camera
    associate=camera.associate_inventory
    def unknown(*args):
        report=associate(*args)
        report['observations'].append({'category':None,'status':'UNVERIFIED','candidate_directed_edge_keys':[]})
        return report
    monkeypatch.setattr(camera,'associate_inventory',unknown)
    with pytest.raises(Refused,match='camera_association_unverified'):LocalJavaBridge(camera_preview)


def test_bad_final_native_candidate_refuses_the_whole_response(camera_preview,monkeypatch):
    bridge=LocalJavaBridge(camera_preview);execute=bridge._execute
    primer=copy.deepcopy(bridge.cache[bridge.binding('inventory')][1]['cases'][0]['candidates'][0])
    def bypassed(*args):
        report=execute(*args);report['cases'][0]['candidates'][-1]=copy.deepcopy(primer);return report
    monkeypatch.setattr(bridge,'_execute',bypassed)
    with pytest.raises(Refused,match='trace_or_exclusion_violation'):
        bridge.route('speed_alternatives',policy('speed_cameras'),force_refresh=True)
    assert bridge.binding('speed_alternatives',policy('speed_cameras')) not in bridge.cache


def test_native_postcheck_rejects_only_the_selected_camera_direction(camera_preview,tmp_path):
    import subprocess
    bridge=LocalJavaBridge(camera_preview)
    rows=bridge._camera_report['observations']
    keys={category:next(row['candidate_directed_edge_keys'] for row in rows if row['category']==category)
          for category in ('speed_cameras','red_light_cameras')}
    path=tmp_path/'keys.json';path.write_text(json.dumps(keys))
    harness=tmp_path/'CameraPostcheck.java'
    harness.write_text(r'''import com.graphhopper.*;
import com.graphhopper.jackson.Jackson;
import com.graphhopper.routing.weighting.Weighting;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.dataformat.yaml.YAMLFactory;
import java.io.File;
import java.net.URLClassLoader;
import java.lang.reflect.*;
import java.util.*;
public class CameraPostcheck {
 public static void main(String[] args) throws Exception {
  var compiler=javax.tools.ToolProvider.getSystemJavaCompiler();
  if(compiler==null || compiler.run(null,null,null,"-classpath",args[0],"-d",args[4],args[3])!=0)
   throw new IllegalStateException("checker compilation failed");
  try(var loader=new URLClassLoader(new java.net.URL[]{new File(args[4]).toURI().toURL()},CameraPostcheck.class.getClassLoader())) {
   var checker=Class.forName("ReadOnlyRouteRegression",true,loader);
   var validate=checker.getDeclaredMethod("validate",GraphHopper.class,ResponsePath.class,boolean.class,boolean.class,boolean.class,Set.class,Set.class,Weighting.class);
   validate.setAccessible(true);
   var keys=new ObjectMapper().readTree(new File(args[5]));
   Set<Integer> speed=new TreeSet<>(),red=new TreeSet<>();
   for(var key:keys.get("speed_cameras"))speed.add(key.intValue());
   for(var key:keys.get("red_light_cameras"))red.add(key.intValue());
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
     var trajectory=response.getBest();var weighting=hopper.createWeighting(hopper.getProfile("car"),request.getHints());
     validate.invoke(null,hopper,trajectory,false,false,false,null,reverse==0?red:speed,weighting);
     try {validate.invoke(null,hopper,trajectory,false,false,false,null,reverse==0?speed:red,weighting);}
     catch(InvocationTargetException error) {
      if(!"mandatory directed exclusion violated".equals(error.getCause().getMessage()))throw error;
      refused++;continue;
     }
     throw new IllegalStateException("enforced camera direction accepted");
    }
    if(refused!=2)throw new IllegalStateException("both independent categories required");
    System.out.println("PASS_CAMERA_NATIVE_POSTCHECK refused=2 opposite_controls=2 navigation=DISABLED");
   }finally{hopper.close();}
  }
 }
}''')
    run=subprocess.run(['java','-Xmx512m','--class-path',camera_preview['paths']['jar'],str(harness),
        camera_preview['paths']['jar'],camera_preview['paths']['config'],camera_preview['paths']['graph'],
        str(Path(__file__).resolve().parents[1]/'prototypes/graphhopper11/ReadOnlyRouteRegression.java'),str(tmp_path),str(path)],
        capture_output=True,text=True,timeout=90)
    assert run.returncode==0,run.stdout+run.stderr
    assert 'PASS_CAMERA_NATIVE_POSTCHECK refused=2 opposite_controls=2 navigation=DISABLED' in run.stdout


@pytest.mark.skipif(os.environ.get('GH11_BROWSER_ACCEPTANCE')!='1',reason='Explicit isolated Chromium acceptance not requested')
def test_real_chromium_registered_camera_exclusion_restores_policy_and_retains_storage(camera_preview,monkeypatch):
    from prototypes.graphhopper11.isolated_app import create_app
    from test_gh11_isolated_app import _run_real_browser
    app=create_app(camera_preview,password='f'*64)
    _run_real_browser(app,monkeypatch,'browser-camera-acceptance.cjs','PASS_ISOLATED_CAMERA_HTTP',{'execute':2,'validate':2})


def test_camera_opt_in_without_surface_import_proof_refuses(camera_preview,tmp_path,monkeypatch):
    manifest=rebind(camera_preview,tmp_path,'speed_primary',no_unpaved=False)
    execute=Mock(side_effect=AssertionError('Missing proof must not route'))
    monkeypatch.setattr(LocalJavaBridge,'_execute',execute)
    with pytest.raises(Refused,match='camera_inventory_case_required'):LocalJavaBridge(manifest)
    execute.assert_not_called()


def test_camera_and_crossing_exclusions_compose_without_erasing_either(camera_preview,tmp_path):
    registry=json.loads(Path(camera_preview['paths']['registry']).read_text())
    registry['crossing_inventory_case']='inventory'
    for case in registry['cases']:
        if case['id']=='speed_primary':case['no_railway_crossings']=True
    path=tmp_path/'registry.json';path.write_text(json.dumps(registry))
    manifest=build_manifest(**{key:camera_preview['paths'][key] for key in ('jar','graph','source','config')},registry=path)
    result=LocalJavaBridge(manifest).route('speed_primary',policy('speed_cameras','railway_crossings'))
    assert all(row['state']=='COMPILED' for row in result['policy_report']['rules'])
    for row in result['candidates']:
        assert row['source_camera_evidence']['excluded_categories']==['speed_cameras']
        assert row['source_crossing_evidence']['status']=='BOUNDED_MAPPED_CROSSING_KEYS_EXCLUDED'
        assert not set(result['blocked_edge_keys']).intersection(row['directed_edge_keys'])
        assert not row['navigation_allowed']
