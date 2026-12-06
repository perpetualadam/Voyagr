"""Bounded relation-role camera association; actual native graph controls."""
import copy
import hashlib
import os
from pathlib import Path
from unittest.mock import Mock
import xml.etree.ElementTree as ET

import pytest

from prototypes.graphhopper11 import camera_association as camera
from prototypes.graphhopper11 import surface_policy as source
from test_gh11_crossing_association import RAW


def camera_source(reverse=False):
    tree=ET.fromstring(RAW)
    road=tree.find('./way[@id="10"]')
    for child in list(road):
        if child.tag=='nd':road.remove(child)
    tags=list(road)
    for child in tags:road.remove(child)
    refs=[1,51,3,52,2]
    for node in (reversed(refs) if reverse else refs):ET.SubElement(road,'nd',ref=str(node))
    road.extend(tags)
    tree.extend(ET.fromstring('''<osm>
      <node id="51" lat="0" lon="0.004"/><node id="52" lat="0" lon="0.016"/>
      <node id="90" lat="0.00001" lon="0.01"><tag k="highway" v="speed_camera"/><tag k="direction" v="270"/></node>
      <node id="92" lat="0.00002" lon="0.01"><tag k="highway" v="speed_camera"/><tag k="direction" v="90"/></node>
      <node id="93" lat="0.001" lon="0.01"><tag k="highway" v="traffic_signals"/></node>
      <node id="94" lat="0.002" lon="0.01"><tag k="highway" v="traffic_signals"/></node>
      <relation id="500"><member type="node" ref="51" role="from"/><member type="node" ref="90" role="device"/><member type="node" ref="52" role="to"/><tag k="type" v="enforcement"/><tag k="enforcement" v="maxspeed"/></relation>
      <relation id="501"><member type="node" ref="52" role="from"/><member type="node" ref="90" role="device"/><member type="node" ref="51" role="to"/><tag k="type" v="enforcement"/><tag k="enforcement" v="maxspeed"/></relation>
      <relation id="502"><member type="node" ref="51" role="from"/><member type="node" ref="93" role="device"/><member type="node" ref="52" role="to"/><tag k="type" v="enforcement"/><tag k="enforcement" v="traffic_signals"/></relation>
    </osm>'''))
    tree[:]=sorted(tree,key=lambda e:({'node':0,'way':1,'relation':2}[e.tag],int(e.get('id'))))
    return ET.tostring(tree)


def snapshot(tmp_path, raw=None):
    raw=camera_source() if raw is None else raw
    path=tmp_path/'source.osm';path.write_bytes(raw)
    return source.load_source(path,hashlib.sha256(raw).hexdigest())


def edited(change):
    tree=ET.fromstring(camera_source());change(tree);return ET.tostring(tree)


def test_explicit_roles_classify_speed_and_red_light_without_reclassifying_signals(tmp_path):
    rows,signals=camera.source_relations(snapshot(tmp_path))
    assert signals==[94]
    assert [row['category'] for row in rows[:3]]==['speed_cameras','speed_cameras','red_light_cameras']
    assert all(row['status']=='SOURCE_EXPLICIT_ENFORCEMENT_ROLES' and row['osm_way_id']==10 for row in rows[:3])
    assert rows[0]['source_order_forward'] and not rows[1]['source_order_forward']
    assert rows[-1]['device_node_ids']==[92] and rows[-1]['reason']=='camera_explicit_relation_required'
    assert all('candidate_directed_edge_keys' not in row for row in rows)


@pytest.mark.parametrize('bearing',['0','90','180','270','both','N;S'])
def test_device_bearing_cannot_override_explicit_relation_roles(tmp_path,bearing):
    raw=edited(lambda tree:tree.find('./node[@id="90"]/tag[@k="direction"]').set('v',bearing))
    rows,_=camera.source_relations(snapshot(tmp_path,raw))
    assert rows[0]['status']=='SOURCE_EXPLICIT_ENFORCEMENT_ROLES'
    assert rows[0]['from_node_id']==51 and rows[0]['to_node_id']==52


@pytest.mark.parametrize('change,reason',[
    (lambda t:t.find('./relation[@id="500"]').remove(t.find('./relation[@id="500"]/member[@role="to"]')),'camera_explicit_role_triplet_required'),
    (lambda t:ET.SubElement(t.find('./relation[@id="500"]'),'member',type='node',ref='52',role='from'),'camera_explicit_role_triplet_required'),
    (lambda t:t.find('./relation[@id="500"]/member[@role="from"]').set('type','way'),'camera_explicit_role_triplet_required'),
    (lambda t:t.find('./relation[@id="500"]/member[@role="to"]').set('ref','999'),'camera_role_nodes_missing_or_repeated'),
    (lambda t:t.find('./relation[@id="500"]/member[@role="to"]').set('ref','51'),'camera_role_nodes_missing_or_repeated'),
    (lambda t:t.find('./relation[@id="500"]/tag[@k="enforcement"]').set('v','average_speed'),'camera_enforcement_kind_unsupported'),
    (lambda t:t.find('./relation[@id="500"]/tag[@k="enforcement"]').set('v','maxspeed;traffic_signals'),'camera_enforcement_kind_unsupported'),
    (lambda t:ET.SubElement(t.find('./relation[@id="500"]'),'tag',k='enforcement:conditional',v='maxspeed @ (night)'),'camera_relation_context_unsupported'),
    (lambda t:ET.SubElement(t.find('./node[@id="90"]'),'tag',k='layer',v='1'),'camera_node_context_unsupported'),
    (lambda t:ET.SubElement(t.find('./way[@id="10"]'),'tag',k='bridge',v='yes'),'camera_road_context_unsupported'),
    (lambda t:t.find('./relation[@id="500"]/member[@role="from"]').set('ref','1'),'camera_single_source_road_unverified'),
])
def test_unsupported_relations_stay_visible_and_unverified(tmp_path,change,reason):
    # Starting at 1 alone is still unique; use both shared endpoints for ambiguity.
    def apply(tree):
        change(tree)
        if reason=='camera_single_source_road_unverified':tree.find('./relation[@id="500"]/member[@role="to"]').set('ref','2')
    row=camera.source_relations(snapshot(tmp_path,edited(apply)))[0][0]
    assert row['status']=='UNVERIFIED' and row['reason']==reason


def test_turn_specific_and_interior_junction_contexts_refuse_inference(tmp_path):
    def split(tree):
        tree.find('./relation[@id="500"]/member[@role="to"]').set('ref','4')
    assert camera.source_relations(snapshot(tmp_path,edited(split)))[0][0]['status']=='UNVERIFIED'
    def junction(tree):
        node=ET.SubElement(tree,'node',id='99',lat='0.001',lon='0.01')
        way=ET.SubElement(tree,'way',id='300')
        ET.SubElement(way,'nd',ref='3');ET.SubElement(way,'nd',ref='99');ET.SubElement(way,'tag',k='highway',v='residential')
    row=camera.source_relations(snapshot(tmp_path,edited(junction)))[0][0]
    assert row['status']=='UNVERIFIED' and row['reason']=='camera_interior_junction_unsupported'


def test_standalone_ordinary_signals_are_not_cameras(tmp_path):
    tree=ET.fromstring(camera_source())
    for relation in list(tree.findall('relation')):tree.remove(relation)
    rows,signals=camera.source_relations(snapshot(tmp_path,ET.tostring(tree)))
    assert signals==[93,94]
    assert {row['device_node_ids'][0] for row in rows}=={90,92}
    assert all(row['status']=='UNVERIFIED' for row in rows)


def test_source_code_and_read_bindings_cannot_be_replaced(tmp_path,monkeypatch):
    snap=snapshot(tmp_path)
    with monkeypatch.context() as changed:
        changed.setattr(camera,'_LOADED_VERSION','0'*64)
        with pytest.raises(source.SurfaceRefused,match='camera_validator_changed'):camera.source_relations(snap)
    snap._path.write_bytes(camera_source()+b'\n')
    with pytest.raises(source.SurfaceRefused,match='surface_source_changed'):camera.source_relations(snap)


@pytest.fixture(scope='module',params=[False,True],ids=['source-forward','source-reverse'])
def native_camera(request,tmp_path_factory):
    jar=os.environ.get('GH11_PROTOTYPE_JAR')
    if not jar:pytest.skip('Pinned local GH11 runtime not supplied')
    from prototypes.graphhopper11.surface_routing import prepare_observed_import
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge
    registry={'cases':[{'id':'inventory','points':[[0,0],[0,.02]],'no_unpaved':True,'max_snap_distance_m':1},
                       {'id':'reverse','points':[[0,.02],[0,0]],'no_unpaved':True,'max_snap_distance_m':1}],
              'associations':[{'id':'road','points':[[0,0],[0,.01],[0,.02]],'expected_osm_way_ids':[10],'max_snap_distance_m':1}]}
    manifest=prepare_observed_import(jar,tmp_path_factory.mktemp('camera-native'),camera_source(request.param),registry)
    bridge=LocalJavaBridge(manifest)
    reports=[];execute=bridge._execute
    def capture(*args):
        report=execute(*args);reports.append(copy.deepcopy(report));return report
    bridge._execute=capture
    forward=bridge.route('inventory');reverse=bridge.route('reverse')
    return bridge,reports[0]['cases'][0],forward,reverse


def test_actual_native_direction_uses_roles_not_device_side_or_source_way_order(native_camera):
    bridge,native,forward,reverse=native_camera
    report=camera.associate_inventory(bridge,native['surface_inventory'],native['surface_graph_edges'])
    east,west,red,standalone=report['observations']
    assert all(row['status']=='MATCHED_EXPLICIT_RELATION_AND_OBSERVED_DIRECTION' for row in (east,west,red))
    assert east['candidate_directed_edge_keys'] and red['candidate_directed_edge_keys']==east['candidate_directed_edge_keys']
    assert set(west['candidate_directed_edge_keys'])=={key^1 for key in east['candidate_directed_edge_keys']}
    assert set(east['candidate_directed_edge_keys'])<=set(forward['candidates'][0]['directed_edge_keys'])
    assert not set(east['candidate_directed_edge_keys']).intersection(reverse['candidates'][0]['directed_edge_keys'])
    edge_to_way={row['edge_key']:row['osm_way_id'] for row in native['surface_inventory']}
    assert all(edge_to_way[key&~1]==10 for row in (east,west,red) for key in row['candidate_directed_edge_keys'])
    assert any(row['osm_way_id']==13 for row in native['surface_inventory'])
    assert any(row['osm_way_id']==14 for row in native['surface_inventory'])
    assert report['signal_nodes_without_red_light_relation']==[94]
    assert not standalone['candidate_directed_edge_keys']
    assert east['numeric_bearings_used'] is False
    assert report['source_version']==bridge.manifest['source_version'] and report['graph_version']==bridge.manifest['graph_version']
    assert report['inventory_identity'] and report['import_receipt_identity'] and report['validator_version']
    assert not report['routing_allowed'] and not report['navigation_allowed']
    assert report['mandatory_avoidance']==report['hazard_coverage']==report['freshness']=='UNVERIFIED'


@pytest.mark.parametrize('fault',['missing','wrong_way','displaced','duplicate','truncated'])
def test_changed_native_inventory_cannot_propose_camera_keys(native_camera,fault):
    bridge,native,_,_=native_camera
    rows=copy.deepcopy(native['surface_inventory'])
    if fault=='missing':rows.pop()
    elif fault=='wrong_way':rows[0]['osm_way_id']=999
    elif fault=='displaced':rows[0]['geometry'][0][0]+=.0001
    elif fault=='duplicate':rows[1]['edge_key']=rows[0]['edge_key']
    else:rows[0]['geometry']=rows[0]['geometry'][:1]
    with pytest.raises(source.SurfaceRefused):camera.associate_inventory(bridge,rows,native['surface_graph_edges'])


def test_unprimed_stale_or_mixed_context_cannot_supply_camera_authority(native_camera,monkeypatch):
    bridge,native,_,_=native_camera
    args=(bridge,native['surface_inventory'],native['surface_graph_edges'])
    with monkeypatch.context() as changed:
        changed.setattr(bridge,'_surface_inventory_identity',None)
        with pytest.raises(source.SurfaceRefused,match='camera_native_inventory_unprimed'):camera.associate_inventory(*args)
    with monkeypatch.context() as changed:
        changed.setattr(bridge,'_surface_inventory_identity','0'*64)
        with pytest.raises(source.SurfaceRefused,match='camera_native_inventory_changed'):camera.associate_inventory(*args)
    with monkeypatch.context() as changed:
        changed.setattr(bridge.surface_context,'graph_version','0'*64)
        with pytest.raises(source.SurfaceRefused,match='camera_context_binding'):camera.associate_inventory(*args)


@pytest.mark.parametrize('category',['speed_cameras','red_light_cameras','other_cameras'])
def test_camera_association_does_not_activate_avoidance(native_camera,monkeypatch,category):
    from prototypes.graphhopper11.isolated_app import PolicyRefused
    bridge,_,_,_=native_camera
    execute=Mock(side_effect=AssertionError('Mandatory camera avoidance remains unproven'))
    monkeypatch.setattr(bridge,'_execute',execute)
    with pytest.raises(PolicyRefused):
        bridge.route('inventory',{'profile':'car','requirements':[{'category':category,'enabled':True,'mode':'mandatory'}]})
    execute.assert_not_called()


def test_changed_read_cannot_hide_behind_restored_source(tmp_path,monkeypatch):
    snap=snapshot(tmp_path);read=source._read;calls=[]
    def swapped(path):
        calls.append(True)
        return camera_source()+b'\n' if len(calls)==4 else read(path)
    monkeypatch.setattr(source,'_read',swapped)
    with pytest.raises(source.SurfaceRefused,match='camera_source_changed'):camera.source_relations(snap)


@pytest.mark.parametrize('fault',['graph','import_log'])
def test_stale_graph_or_import_execution_evidence_refuses(native_camera,fault):
    from prototypes.graphhopper11.isolated_app import Refused
    bridge,native,_,_=native_camera
    path=Path(bridge.manifest['paths']['graph'])/'properties' if fault=='graph' else bridge.surface_context.log
    before=path.read_bytes()
    try:
        path.write_bytes(before+b'changed')
        with pytest.raises((Refused,source.SurfaceRefused)):
            camera.associate_inventory(bridge,native['surface_inventory'],native['surface_graph_edges'])
    finally:path.write_bytes(before)


def test_signal_device_without_speed_enforcement_is_not_promoted_to_speed_camera(tmp_path):
    def wrong_device(tree):tree.find('./relation[@id="500"]/member[@role="device"]').set('ref','94')
    rows,signals=camera.source_relations(snapshot(tmp_path,edited(wrong_device)))
    assert rows[0]['status']=='UNVERIFIED' and rows[0]['reason']=='camera_device_kind_unverified'
    assert 94 in signals


def test_optional_force_or_section_roles_require_a_separate_supported_contract(tmp_path):
    for role in ('force','section'):
        def extra(tree):ET.SubElement(tree.find('./relation[@id="500"]'),'member',type='node',ref='94',role=role)
        row=camera.source_relations(snapshot(tmp_path,edited(extra)))[0][0]
        assert row['status']=='UNVERIFIED' and row['reason']=='camera_explicit_role_triplet_required'


def test_internal_grade_context_is_not_hidden_by_plain_way_tags(tmp_path):
    def grade(tree):ET.SubElement(tree.find('./node[@id="3"]'),'tag',k='layer',v='1')
    row=camera.source_relations(snapshot(tmp_path,edited(grade)))[0][0]
    assert row['status']=='UNVERIFIED' and row['reason']=='camera_interval_node_context_unsupported'


@pytest.mark.parametrize('kind', ['way', 'node', 'relation'])
def test_unsupported_marker_is_not_hidden_by_valid_camera_relations(tmp_path, kind):
    tree = ET.fromstring(camera_source())
    tree.remove(tree.find('./node[@id="92"]'))
    if kind == 'way':
        ET.SubElement(tree.find('./way[@id="11"]'), 'tag', k='enforcement', v='maxspeed')
    elif kind == 'node':
        marker = ET.SubElement(tree, 'node', id='999', lat='0.008', lon='0.01')
        ET.SubElement(marker, 'tag', k='type', v='enforcement')
    else:
        marker = ET.SubElement(tree, 'relation', id='999')
        ET.SubElement(marker, 'tag', k='highway', v='speed_camera')
    rows, _ = camera.source_relations(snapshot(tmp_path, ET.tostring(tree)))
    assert len(rows) == 4
    assert sum(row['status'] == 'SOURCE_EXPLICIT_ENFORCEMENT_ROLES' for row in rows) == 3
    assert sum(row['status'] == 'UNVERIFIED' for row in rows) == 1


@pytest.mark.parametrize('kind,tags', [
    ('way', {'highway':'speed_camera'}), ('way', {'type':'enforcement'}),
    ('way', {'enforcement:maxspeed':'yes'}), ('node', {'type':'enforcement'}),
    ('relation', {'highway':'speed_camera'}),
])
def test_all_unsupported_hint_forms_are_unverified(tmp_path, kind, tags):
    tree = ET.fromstring(camera_source())
    tree.remove(tree.find('./node[@id="92"]'))
    if kind == 'way':
        marker = tree.find('./way[@id="11"]')
        for tag in marker.findall('tag'):
            if tag.get('k') in tags:
                marker.remove(tag)
    else:
        marker = ET.SubElement(tree, kind, id='999',
            **(dict(lat='0.008', lon='0.01') if kind == 'node' else {}))
    for key, value in tags.items():
        ET.SubElement(marker, 'tag', k=key, v=value)
    rows, _ = camera.source_relations(snapshot(tmp_path, ET.tostring(tree)))
    assert len(rows) == 4
    assert sum(row['status'] == 'UNVERIFIED' for row in rows) == 1


def test_relation_coverage_does_not_hide_node_enforcement_type(tmp_path):
    tree = ET.fromstring(camera_source())
    tree.remove(tree.find('./node[@id="92"]'))
    ET.SubElement(tree.find('./node[@id="90"]'), 'tag', k='type', v='enforcement')
    rows, _ = camera.source_relations(snapshot(tmp_path, ET.tostring(tree)))
    assert len(rows) == 4
    assert rows[-1]['status'] == 'UNVERIFIED'
    assert rows[-1]['device_node_ids'] == [90]


@pytest.mark.parametrize('extra_nodes,accepted', [(61,True), (62,False)])
def test_unknown_marker_rows_preserve_observation_budget(tmp_path, extra_nodes, accepted):
    tree = ET.fromstring(camera_source())
    tree.remove(tree.find('./node[@id="92"]'))
    for index in range(extra_nodes):
        marker = ET.SubElement(tree, 'node', id=str(1000+index), lat='0.008', lon='0.01')
        ET.SubElement(marker, 'tag', k='type', v='enforcement')
    snap = snapshot(tmp_path, ET.tostring(tree))
    if accepted:
        assert len(camera.source_relations(snap)[0]) == 64
    else:
        with pytest.raises(source.SurfaceRefused, match='camera_observation_limits'):
            camera.source_relations(snap)
