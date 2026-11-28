"""Source-surface comparison is evidence only, never a route capability."""
import copy
import dataclasses
import hashlib
import json
import os
from pathlib import Path
import subprocess

import pytest

from prototypes.graphhopper11 import surface_policy as policy

GRAPH = 'a'*64


def source(tmp_path, body='<way id="10"><tag k="highway" v="track"/><tag k="surface" v="asphalt"/></way>'):
    path=tmp_path/'source.osm'
    path.write_text('<osm version="0.6">'+body+'</osm>')
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    return path,policy.load_source(path,digest)


def check(snapshot, rows=None, **kwargs):
    return policy.validate_observed_surfaces(snapshot,
        rows if rows is not None else [{'edge_key':2,'osm_way_id':10,'surface':'ASPHALT'}],
        **dict(source_version=snapshot.source_version,graph_version=GRAPH,expected_graph_version=GRAPH,**kwargs))


@pytest.mark.parametrize('tag,expected', list(policy.PAVED.items()))
def test_explicit_paved_allowlist_has_no_navigation_authority(tag,expected):
    tags={'highway':'track','surface':tag}
    before=copy.deepcopy(tags)
    result=policy.classify_tags(tags)
    assert result['classification']=='EXPLICIT_MAPPED_PAVED' and result['expected_surface']==expected
    assert result['routing_allowed'] is False and result['navigation_allowed'] is False
    assert result['mandatory_avoidance']=='UNVERIFIED' and tags==before


@pytest.mark.parametrize('tag,expected', list(policy.EXCLUDED.items()))
def test_nonallowlisted_surfaces_remain_excluded_even_on_primary_roads(tag,expected):
    result=policy.classify_tags({'highway':'primary','surface':tag})
    assert result['classification']=='EXCLUDED_SURFACE' and result['expected_surface']==expected
    assert result['reason']=='surface_not_allowlisted'


@pytest.mark.parametrize('tags,reason', [
    ({'highway':'primary'},'surface_missing'), ({'surface':''},'surface_missing'),
    ({'surface':'mystery'},'surface_unrecognized'), ({'surface':'ASPHALT'},'surface_unrecognized'),
    ({'surface':'asphalt;gravel'},'surface_syntax_ambiguous'),
    ({'surface':'concrete:plates'},'surface_syntax_ambiguous'),
    ({'surface':'asphalt:lanes'},'surface_syntax_ambiguous'),
    ({'surface':' asphalt'},'surface_syntax_ambiguous'),
    ({'surface':'asphalt','surface:backward':'gravel'},'surface_context_unsupported'),
    ({'surface:forward':'asphalt'},'surface_context_unsupported'),
    ({'surface':'asphalt','surface:conditional':'gravel @ (wet)'},'surface_context_unsupported'),
    ({'surface':'asphalt','surface:lanes':'asphalt|gravel'},'surface_context_unsupported'),
    ({'surface':'asphalt','source:surface':'survey'},'surface_context_unsupported'),
    ({'surface':'asphalt','Surface:backward':'gravel'},'surface_context_unsupported'),
])
def test_missing_mixed_directional_conditional_and_normalized_unknowns_never_pass(tags,reason):
    result=policy.classify_tags(tags)
    assert result['classification']=='UNVERIFIED' and result['reason']==reason
    assert not result['routing_allowed']


@pytest.mark.parametrize('bad',[None, [], {'surface':True}, {'surface':None}, {'':'asphalt'},
    {'surface':'asphalt',' surface:backward':'gravel'}, {'surface':'asphalt\x00'},
    {'surface':'a'*4097}, {'x'*257:'a'}, {str(i):'a' for i in range(129)}])
def test_malformed_tags_refuse_without_coercion(bad):
    with pytest.raises(policy.SurfaceRefused,match='surface_tags_contract'):
        policy.classify_tags(bad)


def test_snapshot_binds_complete_source_and_preserves_immutable_way_tags(tmp_path):
    path,snapshot=source(tmp_path)
    row=snapshot.classify_way(10)
    result=check(snapshot)
    assert row['classification']=='EXPLICIT_MAPPED_PAVED'
    assert result['status']=='PASS_SOURCE_SURFACE_CHECKS_ONLY'
    assert result['graph_association']==result['route_traversal']==result['surface_coverage']=='UNVERIFIED'
    assert result['mandatory_avoidance']=='UNVERIFIED'
    assert not result['routing_allowed'] and not result['navigation_allowed']
    assert str(tmp_path) not in json.dumps(result) and 'highway' not in json.dumps(result)
    with pytest.raises(TypeError):snapshot._ways[10]['surface']='gravel'
    with pytest.raises(dataclasses.FrozenInstanceError):snapshot.source_version='b'*64
    path.write_text(path.read_text().replace('track','primary'))
    with pytest.raises(policy.SurfaceRefused,match='surface_source_changed'):check(snapshot)


def test_changed_validator_refuses_existing_snapshot(tmp_path,monkeypatch):
    _,snapshot=source(tmp_path)
    monkeypatch.setattr(policy,'_validator_version',lambda:'b'*64)
    with pytest.raises(policy.SurfaceRefused,match='surface_validator_changed'):check(snapshot)


@pytest.mark.parametrize('tags', ['<tag k="surface" v="gravel"/>','',
    '<tag k="surface" v="mystery"/>',
    '<tag k="surface" v="asphalt"/><tag k="surface:backward" v="gravel"/>'])
def test_native_asphalt_claim_cannot_override_raw_source_context(tmp_path,tags):
    _,snapshot=source(tmp_path,'<way id="10">'+tags+'</way>')
    with pytest.raises(policy.SurfaceRefused):check(snapshot)


@pytest.mark.parametrize('fault',['source','graph','expected_graph','unknown_way','wrong_surface','edge_bool','way_bool',
    'missing_field','extra_field','empty','oversize','mapping_conflict','missing_surface','lowercase'])
def test_observation_bindings_coverage_and_types_refuse(tmp_path,fault):
    _,snapshot=source(tmp_path,'<way id="10"><tag k="surface" v="asphalt"/></way><way id="11"><tag k="surface" v="asphalt"/></way>')
    row={'edge_key':2,'osm_way_id':10,'surface':'ASPHALT'};rows=[row]
    options={'source_version':snapshot.source_version,'graph_version':GRAPH,'expected_graph_version':GRAPH}
    if fault=='source':options['source_version']='b'*64
    elif fault=='graph':options['graph_version']='b'*64
    elif fault=='expected_graph':options['expected_graph_version']=None
    elif fault=='unknown_way':row['osm_way_id']=999
    elif fault=='wrong_surface':row['surface']='CONCRETE'
    elif fault=='edge_bool':row['edge_key']=True
    elif fault=='way_bool':row['osm_way_id']=True
    elif fault=='missing_field':row.pop('surface')
    elif fault=='extra_field':row['verified']=True
    elif fault=='empty':rows=[]
    elif fault=='oversize':rows=[row]*(policy.MAX_OBSERVATIONS+1)
    elif fault=='mapping_conflict':rows.append(dict(row,edge_key=3,osm_way_id=11))
    elif fault=='missing_surface':row['surface']='MISSING'
    elif fault=='lowercase':row['surface']='asphalt'
    with pytest.raises(policy.SurfaceRefused):
        policy.validate_observed_surfaces(snapshot,rows,**options)


def test_every_observation_is_checked_and_no_partial_report_published(tmp_path):
    _,snapshot=source(tmp_path,'<way id="10"><tag k="surface" v="asphalt"/></way><way id="11"><tag k="surface" v="gravel"/></way>')
    rows=[{'edge_key':2,'osm_way_id':10,'surface':'ASPHALT'},
          {'edge_key':4,'osm_way_id':11,'surface':'GRAVEL'}]
    with pytest.raises(policy.SurfaceRefused,match='surface_not_allowlisted'):check(snapshot,rows)


@pytest.mark.parametrize('body',[
    '<way id="10"><tag k="surface" v="asphalt"/><tag k="surface" v="gravel"/></way>',
    '<way id="10"/><way id="10"/>', '<way id="0"/>', '<way id="-1"/>',
    '<way id="10" visible="false"/>','<way id="10" action="delete"/>',
    '<way id="10"><unknown/></way>',
    '<way id="10"/><relation id="1"><tag k="surface:conditional" v="gravel @ (wet)"/></relation>',
    '<way id="10"/><node id="1"><tag k="surface" v="gravel"/></node>',
    '<way id="10"/><node id="1"><nested><tag k="surface" v="gravel"/></nested></node>',
    '<way id="10"><tag k="surface" v="asphalt" proof="true"/></way>',
    '<way id="9223372036854775808"/>', '',
])
def test_incomplete_or_ambiguous_source_structures_refuse(tmp_path,body):
    with pytest.raises(policy.SurfaceRefused):source(tmp_path,body)


@pytest.mark.parametrize('data',[b'not XML',b'<osmChange version="0.6"/>',
    b'<!DOCTYPE osm [<!ENTITY x "asphalt">]><osm version="0.6"><way id="10"><tag k="surface" v="&x;"/></way></osm>',
    '<!DOCTYPE osm [<!ENTITY x "asphalt">]><osm version="0.6"><way id="10"/></osm>'.encode('utf-16'),
    b'<osm version="0.6"><way id="10"><tag k="surface" v="asphalt"/></way></osm>\x00'])
def test_unsupported_xml_and_entities_refuse(tmp_path,data):
    path=tmp_path/'source.osm';path.write_bytes(data)
    with pytest.raises(policy.SurfaceRefused,match='surface_source_xml_contract'):
        policy.load_source(path,hashlib.sha256(data).hexdigest())


def test_wrong_source_identity_and_symlink_refuse(tmp_path):
    path,snapshot=source(tmp_path)
    with pytest.raises(policy.SurfaceRefused,match='surface_source_mismatch'):policy.load_source(path,'b'*64)
    link=tmp_path/'link.osm';link.symlink_to(path)
    with pytest.raises(policy.SurfaceRefused,match='surface_source_symlink'):policy.load_source(link,snapshot.source_version)


def test_source_way_and_byte_limits_are_enforced(tmp_path,monkeypatch):
    monkeypatch.setattr(policy,'MAX_WAYS',1)
    with pytest.raises(policy.SurfaceRefused,match='surface_source_way_contract'):
        source(tmp_path,'<way id="10"/><way id="11"/>')
    monkeypatch.setattr(policy,'MAX_SOURCE_BYTES',4)
    with pytest.raises(policy.SurfaceRefused,match='surface_source_limits'):source(tmp_path)


def test_matching_source_observations_never_enable_mandatory_compilation(tmp_path):
    from prototypes.graphhopper11.policy_compiler import compile_policy
    _,snapshot=source(tmp_path)
    evidence=check(snapshot)
    report=compile_policy({'profile':'car','requirements':[{'category':'unpaved','enabled':True,'mode':'mandatory'}]},
        registered_no_motorways=True,registered_no_tolls=True,registered_no_ferries=True)
    assert evidence['status']=='PASS_SOURCE_SURFACE_CHECKS_ONLY'
    assert report['route_preview_allowed'] is False
    assert report['unresolved_mandatory'][0]['category']=='unpaved'
    assert report['navigation_allowed'] is False


def test_report_and_classification_are_not_mutable_source_or_observation_aliases(tmp_path):
    _,snapshot=source(tmp_path)
    supplied=[{'edge_key':2,'osm_way_id':10,'surface':'ASPHALT'}]
    result=check(snapshot,supplied)
    supplied[0]['surface']='GRAVEL'
    result['observations'][0]['surface']='GRAVEL'
    assert check(snapshot)['observations'][0]['surface']=='ASPHALT'
    with pytest.raises(TypeError):policy.AUTHORITY['routing_allowed']=True


@pytest.mark.skipif(not os.environ.get('GH11_PROTOTYPE_JAR'),reason='Pinned local GH11 runtime not supplied')
def test_actual_gh11_parser_counterexamples_require_raw_source_refusal(tmp_path):
    import xml.etree.ElementTree as ET
    jar=Path(os.environ['GH11_PROTOTYPE_JAR']).resolve()
    with jar.open('rb') as stream:
        assert hashlib.file_digest(stream,'sha256').hexdigest()=='8462f758d9ea49edaded557cec5c687a0a24f004ec371cd4daaeb0534824ea33'
    probe=Path(__file__).resolve().parents[1]/'prototypes/graphhopper11/SurfaceClassificationAudit.java'
    run=subprocess.run(['java','-Xmx128m','--class-path',str(jar),str(probe)],cwd=tmp_path,
        capture_output=True,text=True,timeout=30,check=False)
    assert run.returncode==0,run.stderr[-2000:]
    assert len(run.stdout)<65536
    lines=[line.split(' ',1)[1] for line in run.stdout.splitlines() if line.startswith('VOYAGR_GH11_SURFACE_AUDIT ')]
    assert len(lines)==1
    report=json.loads(lines[0])
    assert report['engine_version']=='11.1'
    assert report['routing_executed'] is False and report['graph_imported'] is False
    assert report['navigation_allowed'] is False
    rows={row['id']:row for row in report['cases']}
    assert len(rows)==27
    assert rows['paved_track']['legacy_proxy_penalized'] is True
    assert rows['gravel_primary']['legacy_proxy_penalized'] is False
    assert rows['base_and_directional_override']['surface']==rows['base_and_directional_override']['reverse_surface']=='ASPHALT'
    assert rows['colon_suffix']['surface']=='ASPHALT'
    approved=refused=0
    for row in rows.values():
        document=ET.Element('osm',version='0.6');way=ET.SubElement(document,'way',id='10')
        for k,v in row['tags'].items():ET.SubElement(way,'tag',k=k,v=v)
        path=tmp_path/'native-case.osm';path.write_bytes(ET.tostring(document))
        snapshot=policy.load_source(path,hashlib.sha256(path.read_bytes()).hexdigest())
        evidence=[{'edge_key':2,'osm_way_id':10,'surface':row['surface']}]
        classification=policy.classify_tags(row['tags'])
        if classification['classification']=='EXPLICIT_MAPPED_PAVED':
            assert classification['expected_surface']==row['surface']
            assert check(snapshot,evidence)['navigation_allowed'] is False
            approved+=1
        else:
            with pytest.raises(policy.SurfaceRefused):check(snapshot,evidence)
            refused+=1
    assert approved==8 and refused==19


def test_repeated_traversals_classify_each_source_way_once_per_call(tmp_path,monkeypatch):
    _,snapshot=source(tmp_path)
    original=policy.SourceSnapshot._classify_way;calls=[]
    def counted(self,way_id):
        calls.append(way_id)
        return original(self,way_id)
    monkeypatch.setattr(policy.SourceSnapshot,'_classify_way',counted)
    rows=[{'edge_key':key,'osm_way_id':10,'surface':'ASPHALT'} for key in (2,3,2)]
    result=check(snapshot,rows)
    assert calls==[10] and len(result['observations'])==3
    check(snapshot,rows)
    assert calls==[10,10]  # No cross-call cache bypasses source revalidation.


def test_source_change_during_batch_refuses_before_publishing(tmp_path,monkeypatch):
    path,snapshot=source(tmp_path)
    original=policy.SourceSnapshot._classify_way
    def changed(self,way_id):
        result=original(self,way_id)
        path.write_text(path.read_text().replace('asphalt','gravel'))
        return result
    monkeypatch.setattr(policy.SourceSnapshot,'_classify_way',changed)
    with pytest.raises(policy.SurfaceRefused,match='surface_source_changed'):check(snapshot)


@pytest.mark.parametrize('version',[None,True,'A'*64,'0'*63,'not-a-digest'])
def test_invalid_source_binding_refuses_before_any_file_access(version):
    with pytest.raises(policy.SurfaceRefused,match='surface_source_version_contract'):
        policy.load_source('/missing-operator-source.osm',version)


@pytest.mark.parametrize('way_id',[0,-1,True,'10',2**63])
def test_unknown_or_malformed_way_identity_is_not_coerced(tmp_path,way_id):
    _,snapshot=source(tmp_path)
    with pytest.raises(policy.SurfaceRefused,match='surface_way_contract'):snapshot.classify_way(way_id)


def test_caller_mutation_during_source_lookup_cannot_change_compared_row(tmp_path,monkeypatch):
    _,snapshot=source(tmp_path)
    rows=[{'edge_key':2,'osm_way_id':10,'surface':'ASPHALT'}]
    original=policy.SourceSnapshot._classify_way
    def changed(self,way_id):
        rows[0]['surface']='GRAVEL'
        return original(self,way_id)
    monkeypatch.setattr(policy.SourceSnapshot,'_classify_way',changed)
    result=check(snapshot,rows)
    assert rows[0]['surface']=='GRAVEL'
    assert result['observations'][0]['surface']=='ASPHALT'
    assert result['navigation_allowed'] is False


def test_in_place_validator_update_cannot_mint_new_snapshot_without_reload(tmp_path,monkeypatch):
    path,snapshot=source(tmp_path)
    monkeypatch.setattr(policy,'_validator_version',lambda:'b'*64)
    with pytest.raises(policy.SurfaceRefused,match='surface_validator_changed'):
        policy.load_source(path,snapshot.source_version)


@pytest.mark.parametrize('shape,part',[
    ([[0,0],[.01,0],[.02,0]],[[.002,0],[.018,0]]),
    ([[.02,0],[0,0]],[[.018,0],[.002,0]]),
    ([[0,0],[.01,.004],[.02,0]],[[.002,.0008],[.01,.004],[.018,.0008]]),
])
def test_exact_quantized_virtual_subcurve_accepts_forward_reverse_and_bends(shape,part):
    from prototypes.graphhopper11.surface_routing import _check_interval
    _check_interval(shape,part)


@pytest.mark.parametrize('part',[
    [[.002,.0008],[.018,.0008]], # Shortcut across a source bend.
    [[.002,.0008001],[.01,.004],[.018,.0008]], # Nearby parallel geometry is not association.
    [[.018,.0008],[.01,.004],[.002,.0008]], # Wrong directed orientation.
    [[.002,.0008],[.01,.003],[.018,.0008]], # Displaced interior geometry.
])
def test_exact_quantized_virtual_subcurve_refuses_unproved_geometry(part):
    from prototypes.graphhopper11.surface_routing import _check_interval
    with pytest.raises(policy.SurfaceRefused,match='surface_virtual_geometry_unverified'):
        _check_interval([[0,0],[.01,.004],[.02,0]],part)
