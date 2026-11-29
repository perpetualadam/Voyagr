"""Operator-owned file intake; no production sources, servers or device data."""
import copy
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from unittest.mock import Mock

import pytest

from prototypes.graphhopper11 import operator_source_preview as operator
from test_gh11_crossing_association import RAW


def sha(data):return hashlib.sha256(data).hexdigest()


@pytest.fixture
def inputs(tmp_path):
    case={'id':'route','points':[[0,0],[0,0.02]],'no_unpaved':True,'max_snap_distance_m':1}
    body={'start':'0,0','end':'0,0.02','avoid_caz':False,'avoid_unpaved':True,'avoidance_mode':'mandatory'}
    registry={'cases':[case]}
    plan=[{'case_id':'route','request':body,'expected_routes':1}]
    values={'source':RAW,'registry':json.dumps(registry).encode(),'plan':json.dumps(plan).encode()}
    paths={}
    for name,data in values.items():
        path=tmp_path/(name+'.input');path.write_bytes(data);paths[name]=path
    return dict(jar=Path(os.environ.get('GH11_PROTOTYPE_JAR',tmp_path/'missing.jar')),
        source_path=paths['source'],source_sha256=sha(RAW),registry_path=paths['registry'],
        registry_sha256=sha(values['registry']),plan_path=paths['plan'],plan_sha256=sha(values['plan']),
        output=tmp_path/'new-preview')


def replace(inputs,key,value):
    data=json.dumps(value).encode();inputs[key+'_path'].write_bytes(data);inputs[key+'_sha256']=sha(data)


@pytest.mark.parametrize('key',['source','registry','plan'])
def test_changed_operator_input_refuses_before_import(inputs,monkeypatch,key):
    import_graph=Mock(side_effect=AssertionError('No graph work'))
    monkeypatch.setattr(operator,'prepare_observed_import',import_graph)
    inputs[key+'_path'].write_bytes(b'changed private coordinates or token')
    with pytest.raises(operator.OperatorRefused,match='operator_input_changed'):operator.prepare_operator_preview(**inputs)
    import_graph.assert_not_called();assert not inputs['output'].exists()


@pytest.mark.parametrize('key',['source','registry','plan'])
def test_symlink_input_refuses_without_import(inputs,tmp_path,monkeypatch,key):
    original=inputs[key+'_path'];link=tmp_path/(key+'.link');link.symlink_to(original);inputs[key+'_path']=link
    import_graph=Mock();monkeypatch.setattr(operator,'prepare_observed_import',import_graph)
    with pytest.raises(operator.OperatorRefused):operator.prepare_operator_preview(**inputs)
    import_graph.assert_not_called();assert not inputs['output'].exists()


@pytest.mark.parametrize('fault',['duplicate','nan','missing_case','missing_selected_rule','bad_count','unsafe_refusal','no_surface','injected_keys'])
def test_malformed_or_incomplete_plan_refuses_before_import(inputs,monkeypatch,fault):
    registry=json.loads(inputs['registry_path'].read_text());plan=json.loads(inputs['plan_path'].read_text())
    if fault=='duplicate':
        raw=b'{"cases":[],"cases":[]}';inputs['registry_path'].write_bytes(raw);inputs['registry_sha256']=sha(raw)
    elif fault=='nan':
        raw=b'[NaN]';inputs['plan_path'].write_bytes(raw);inputs['plan_sha256']=sha(raw)
    elif fault=='missing_case':replace(inputs,'plan',[])
    elif fault=='missing_selected_rule':plan[0]['request']['avoid_unpaved']=False;replace(inputs,'plan',plan)
    elif fault=='bad_count':plan[0]['expected_routes']=True;replace(inputs,'plan',plan)
    elif fault=='unsafe_refusal':plan[0].pop('expected_routes');plan[0]['expected_refusal']='runtime_changed';replace(inputs,'plan',plan)
    elif fault=='no_surface':registry['cases'][0]['no_unpaved']=False;replace(inputs,'registry',registry)
    elif fault=='injected_keys':registry['cases'][0]['_source_signal_keys']=[0];replace(inputs,'registry',registry)
    import_graph=Mock();monkeypatch.setattr(operator,'prepare_observed_import',import_graph)
    with pytest.raises(operator.OperatorRefused):operator.prepare_operator_preview(**inputs)
    import_graph.assert_not_called();assert not inputs['output'].exists()


@pytest.mark.parametrize('kind',['existing','symlink','unsafe_yaml'])
def test_output_never_overwrites_or_follows_a_symlink(inputs,tmp_path,monkeypatch,kind):
    if kind=='existing':inputs['output'].mkdir();(inputs['output']/'keep').write_text('retained')
    elif kind=='symlink':inputs['output'].symlink_to(tmp_path/'absent-target',target_is_directory=True)
    else:inputs['output']=tmp_path/'bad\nconfig: injected'
    import_graph=Mock();monkeypatch.setattr(operator,'prepare_observed_import',import_graph)
    with pytest.raises(operator.OperatorRefused):operator.prepare_operator_preview(**inputs)
    import_graph.assert_not_called()
    if kind=='existing':assert (inputs['output']/'keep').read_text()=='retained'
    if kind=='symlink':assert not (tmp_path/'absent-target').exists()


def test_failure_keeps_new_artifacts_but_never_issues_success(inputs,monkeypatch):
    def fail(*args):
        (inputs['output']/'partial-import.log').write_text('private coordinates or password')
        raise RuntimeError('private coordinates or password')
    monkeypatch.setattr(operator,'prepare_observed_import',fail)
    with pytest.raises(operator.OperatorRefused,match='operator_acceptance_failed'):operator.prepare_operator_preview(**inputs)
    report=json.loads((inputs['output']/'failure-report.json').read_text())
    assert report=={'status':'REFUSED','reason':'operator_acceptance_failed','navigation_allowed':False,'production_migration':'NO_GO'}
    assert not (inputs['output']/'manifest.json').exists()
    assert not (inputs['output']/'acceptance-report.json').exists()
    assert (inputs['output']/'partial-import.log').exists()


def test_cli_error_does_not_print_private_paths_or_contents(inputs,capsys):
    code=operator.main(['--jar',str(inputs['jar']),'--source-path',str(inputs['source_path']),
        '--registry-path',str(inputs['registry_path']),'--plan-path',str(inputs['plan_path']),
        '--source-sha256','bad','--registry-sha256',inputs['registry_sha256'],
        '--plan-sha256',inputs['plan_sha256'],'--output',str(inputs['output'])])
    assert code==1
    out=capsys.readouterr().out
    assert json.loads(out)['reason']=='operator_hash_contract'
    assert str(inputs['source_path']) not in out and '0,0.02' not in out


native=pytest.mark.skipif(not os.environ.get('GH11_PROTOTYPE_JAR'),reason='Pinned local GH11 JAR required')


@native
def test_actual_operator_files_create_bound_graph_manifest_and_full_request_restore(inputs):
    before={key:inputs[key+'_path'].read_bytes() for key in ('source','registry','plan')}
    report=operator.prepare_operator_preview(**inputs)
    assert report['status']=='PASS_LOCAL_SOURCE_ACCEPTANCE'
    assert report['source_version']==inputs['source_sha256']
    assert report['outcomes'][0]['candidate_count']==1 and report['outcomes'][0]['restore_validated']
    assert report['hazard_coverage']=='UNVERIFIED' and report['source_authenticity']=='UNVERIFIED'
    assert not report['navigation_allowed'] and report['production_migration']=='NO_GO'
    assert stat.S_IMODE(inputs['output'].stat().st_mode)==0o700
    for name in ('manifest.json','acceptance-report.json','ready.json'):
        assert stat.S_IMODE((inputs['output']/name).stat().st_mode)==0o600
    ready=json.loads((inputs['output']/'ready.json').read_text())
    assert ready['manifest_sha256']==sha((inputs['output']/'manifest.json').read_bytes())
    assert ready['report_sha256']==sha((inputs['output']/'acceptance-report.json').read_bytes())
    assert not ready['navigation_allowed']
    assert all(inputs[key+'_path'].read_bytes()==data for key,data in before.items())
    text=(inputs['output']/'acceptance-report.json').read_text()
    assert '0,0.02' not in text and 'geometry' not in text and str(inputs['source_path']) not in text
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge
    manifest=json.loads((inputs['output']/'manifest.json').read_text())
    bridge=LocalJavaBridge(manifest);assert bridge.manifest['graph_version']==report['graph_version']


@native
def test_expected_policy_refusal_is_recorded_without_claiming_no_route(inputs):
    plan=json.loads(inputs['plan_path'].read_text())
    plan[0].pop('expected_routes');plan[0]['expected_refusal']='mandatory_policy_unavailable'
    plan[0]['request']['avoidance_requirements']=[{'category':'other_cameras','enabled':True,'mode':'mandatory'}]
    replace(inputs,'plan',plan)
    report=operator.prepare_operator_preview(**inputs)
    assert report['outcomes']==[{'case_id':'route','outcome':'EXPECTED_REFUSAL',
        'reason':'mandatory_policy_unavailable','route_absence_proven':False}]
    assert not report['navigation_allowed']


@native
@pytest.mark.parametrize('fault',['unexpected_success','wrong_count','changed_input'])
def test_actual_acceptance_failure_cannot_publish_ready_artifacts(inputs,monkeypatch,fault):
    plan=json.loads(inputs['plan_path'].read_text())
    if fault=='unexpected_success':plan[0].pop('expected_routes');plan[0]['expected_refusal']='engine_refused';replace(inputs,'plan',plan)
    elif fault=='wrong_count':plan[0]['expected_routes']=3;replace(inputs,'plan',plan)
    else:
        restore=operator.RegisteredAppRequestBridge.restore
        def changed(self,*args):
            result=restore(self,*args);inputs['source_path'].write_bytes(b'changed');return result
        monkeypatch.setattr(operator.RegisteredAppRequestBridge,'restore',changed)
    with pytest.raises(operator.OperatorRefused):operator.prepare_operator_preview(**inputs)
    assert not (inputs['output']/'manifest.json').exists()
    assert not (inputs['output']/'acceptance-report.json').exists()
    assert (inputs['output']/'failure-report.json').exists()


@native
def test_actual_cli_reports_only_safe_summary(inputs):
    args=[sys.executable,'-m','prototypes.graphhopper11.operator_source_preview']
    for key,value in inputs.items():args+=['--'+key.replace('_','-'),str(value)]
    run=subprocess.run(args,capture_output=True,text=True,timeout=90)
    assert run.returncode==0,run.stdout+run.stderr
    report=json.loads(run.stdout)
    assert report['status']=='PASS_LOCAL_SOURCE_ACCEPTANCE' and not report['navigation_allowed']
    assert 'outcomes' not in report and '0,0.02' not in run.stdout and str(inputs['output']) not in run.stdout


@native
def test_actual_operator_signal_input_runs_source_proof_and_selected_policy(inputs):
    raw=RAW.replace(b'<tag k="railway" v="level_crossing"/>',b'<tag k="railway" v="level_crossing"/><tag k="highway" v="traffic_signals"/>')
    inputs['source_path'].write_bytes(raw);inputs['source_sha256']=sha(raw)
    registry=json.loads(inputs['registry_path'].read_text());primer=registry['cases'][0]
    registry['cases'].append(dict(primer,id='signal',no_traffic_lights=True))
    registry['signal_inventory_case']='route';replace(inputs,'registry',registry)
    plan=json.loads(inputs['plan_path'].read_text())
    body=copy.deepcopy(plan[0]['request']);body['avoidance_requirements']=[{'category':'traffic_lights','enabled':True,'mode':'mandatory'}]
    plan.append({'case_id':'signal','request':body,'expected_routes':1});replace(inputs,'plan',plan)
    report=operator.prepare_operator_preview(**inputs)
    assert len(report['outcomes'])==2 and all(row['restore_validated'] for row in report['outcomes'])
    assert report['outcomes'][0]['policy_fingerprint']!=report['outcomes'][1]['policy_fingerprint']
    assert not report['navigation_allowed'] and report['hazard_coverage']=='UNVERIFIED'


@pytest.mark.parametrize('field',['source_sha256','registry_sha256','plan_sha256'])
def test_missing_hash_format_refuses_before_work(inputs,field):
    inputs[field]='not a hash'
    with pytest.raises(operator.OperatorRefused,match='operator_hash_contract'):operator.prepare_operator_preview(**inputs)
    assert not inputs['output'].exists()


@native
def test_partial_output_write_never_publishes_readiness(inputs,monkeypatch):
    write=operator._write
    def failed_report(path,value):
        if path.name=='acceptance-report.json':raise OSError('private path')
        return write(path,value)
    monkeypatch.setattr(operator,'_write',failed_report)
    with pytest.raises(operator.OperatorRefused):operator.prepare_operator_preview(**inputs)
    assert not (inputs['output']/'ready.json').exists()
    assert (inputs['output']/'failure-report.json').exists()


@pytest.mark.parametrize('tolerance',[None,True,0,2,float('inf')])
def test_unknown_or_loose_snap_tolerance_refuses(inputs,tolerance):
    registry=json.loads(inputs['registry_path'].read_text());registry['cases'][0]['max_snap_distance_m']=tolerance
    replace(inputs,'registry',registry)
    with pytest.raises(operator.OperatorRefused):operator.prepare_operator_preview(**inputs)
    assert not inputs['output'].exists()


def test_numeric_json_overflow_cannot_enter_operator_registry(inputs,monkeypatch):
    raw=inputs['registry_path'].read_bytes().replace(b'{"cases":',b'{"ignored":1e309,"cases":',1)
    inputs['registry_path'].write_bytes(raw);inputs['registry_sha256']=sha(raw)
    import_graph=Mock();monkeypatch.setattr(operator,'prepare_observed_import',import_graph)
    with pytest.raises(operator.OperatorRefused,match='operator_json_contract'):operator.prepare_operator_preview(**inputs)
    import_graph.assert_not_called();assert not inputs['output'].exists()


@native
def test_operator_can_observe_unsurfaced_source_without_selecting_unpaved(inputs):
    from test_gh11_independent_source_observation import observed_source
    raw=observed_source('missing');inputs['source_path'].write_bytes(raw);inputs['source_sha256']=sha(raw)
    registry=json.loads(inputs['registry_path'].read_text());primer=registry['cases'][0]
    primer.pop('no_unpaved');primer['observe_source']=True
    registry['cases'].append(dict(primer,id='camera',no_speed_cameras=True))
    registry['camera_inventory_case']='route';replace(inputs,'registry',registry)
    plan=json.loads(inputs['plan_path'].read_text());plan[0]['request']['avoid_unpaved']=False
    body=copy.deepcopy(plan[0]['request']);body['avoidance_requirements']=[{'category':'speed_cameras','enabled':True,'mode':'mandatory'}]
    plan.append({'case_id':'camera','request':body,'expected_routes':1});replace(inputs,'plan',plan)
    report=operator.prepare_operator_preview(**inputs)
    assert all(row['restore_validated'] for row in report['outcomes'])
    assert report['hazard_coverage']=='UNVERIFIED' and not report['navigation_allowed']


@native
def test_operator_curved_source_preserves_geometry_through_import_and_restore(inputs):
    import xml.etree.ElementTree as ET
    tree = ET.fromstring(RAW)
    ET.SubElement(tree, 'node', id='301', lat='0.000001', lon='0.005')
    tree.find('./way[@id="10"]').insert(1, ET.Element('nd', ref='301'))
    tree[:] = sorted(tree, key=lambda e: ({'node': 0, 'way': 1, 'relation': 2}[e.tag], int(e.get('id'))))
    raw = ET.tostring(tree)
    inputs['source_path'].write_bytes(raw)
    inputs['source_sha256'] = sha(raw)
    report = operator.prepare_operator_preview(**inputs)
    assert report['status'] == 'PASS_LOCAL_SOURCE_ACCEPTANCE'
    assert report['outcomes'][0]['candidate_count'] == 1
    assert report['outcomes'][0]['restore_validated']
    assert inputs['source_path'].read_bytes() == raw
    assert not report['navigation_allowed']
    assert report['production_migration'] == 'NO_GO'
