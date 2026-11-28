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


def test_actual_native_simplified_crossing_matches_only_shared_source_road(native_inventory):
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
    # GH11 actually removed the collinear source crossing from this edge geometry.
    assert all([.01,0] not in edge['geometry'] for edge in native['surface_inventory'] if edge['osm_way_id']==10)
    assert foot['status']=='FOOTPATH_ONLY' and not foot['directed_edge_keys']
    assert report['source_version']==bridge.manifest['source_version']
    assert report['graph_version']==bridge.manifest['graph_version']
    assert report['inventory_identity'] and report['validator_version'] and report['import_receipt_identity']
    assert report['mandatory_avoidance']=='UNVERIFIED' and report['hazard_coverage']=='UNVERIFIED'
    assert not report['routing_allowed'] and not report['navigation_allowed']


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
