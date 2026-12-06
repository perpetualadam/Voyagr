"""Parent-to-extract provenance and closed references; real Osmium when supplied."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock

import pytest

from prototypes.graphhopper11 import region_export as export

RAW = b'''<osm version="0.6">
<node id="1" lat="0" lon="0"/><node id="2" lat="0" lon="0.002"/>
<node id="3" lat="0.001" lon="0.001"/><node id="4" lat="0" lon="0.001"/>
<node id="90" lat="0.00001" lon="0.001"><tag k="highway" v="speed_camera"/></node>
<way id="10"><nd ref="1"/><nd ref="4"/><nd ref="2"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
<way id="20"><nd ref="1"/><nd ref="3"/><nd ref="2"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
<relation id="500"><member type="node" ref="1" role="from"/><member type="node" ref="90" role="device"/>
<member type="node" ref="4" role="to"/><tag k="type" v="enforcement"/><tag k="enforcement" v="maxspeed"/></relation>
</osm>'''
BOUNDS = [-.0001,-.0001,.0021,.0011]


@pytest.mark.parametrize('raw', [b'not XML', b'<!DOCTYPE osm><osm version="0.6"/>',
    '<!DOCTYPE osm><osm version="0.6"/>'.encode('utf-16'), b'<osm version="0.6">\x00</osm>',
    b'<osm version="0.6"><node id="1"/><node id="1"/></osm>',
    b'<osm version="0.6"><node id="-1"/></osm>',
    b'<osm version="0.6"><node id="1"><tag k="a" v="x"/><tag k="a" v="y"/></node></osm>'])
def test_invalid_xml_or_duplicate_objects_refuse(raw):
    with pytest.raises(export.ExportRefused): export.parse(raw)


def test_closure_includes_every_retained_reference():
    objects = export.parse(RAW)
    export.check_closure(objects)
    assert set(export.parse(export.pack(objects))) == set(objects)
    del objects[('n', 90)]
    with pytest.raises(export.ExportRefused, match='reference_closure_incomplete'):
        export.check_closure(objects)


def test_unknown_way_camera_marker_cannot_be_filtered_away():
    import xml.etree.ElementTree as ET
    way = ET.fromstring('<way id="80"><tag k="enforcement" v="maxspeed"/></way>')
    assert export.relevant(way) is True


@pytest.mark.parametrize('mode', ['symlink','directory'])
def test_regular_input_contract(tmp_path, mode):
    target = tmp_path/'data'; target.write_bytes(b'fixture')
    path = tmp_path/'input'
    if mode == 'symlink': path.symlink_to(target)
    else: path.mkdir()
    with pytest.raises(export.ExportRefused, match='regular_input_required'): export.identity(path)


def test_parent_checksum_mismatch_has_no_output_side_effect(tmp_path):
    parent = tmp_path/'parent.osm'; parent.write_bytes(RAW)
    with pytest.raises(export.ExportRefused, match='parent_checksum_mismatch'):
        export.export_region(parent=parent, parent_sha256='0'*64, output_parent=tmp_path, bounds=BOUNDS)
    assert not list(tmp_path.glob('gh11-region-export-*'))


def test_actual_process_timeout_output_and_stderr_budgets(tmp_path):
    with pytest.raises(export.ExportRefused, match='process_timeout'):
        export.run([sys.executable, '-c', 'import time; time.sleep(5)'], tmp_path, .1)
    with pytest.raises(export.ExportRefused, match='process_output_budget'):
        export.run([sys.executable, '-c', f'print("x"*{export.MAX_BYTES+1})'], tmp_path, 5)
    stdout, stderr = export.run([sys.executable, '-c', 'import sys; print("data"); print("warning",file=sys.stderr)'], tmp_path, 5)
    assert stdout == b'data\n' and stderr == b'warning\n'


def test_changed_parent_refuses_and_retains_failure_only(tmp_path, monkeypatch):
    parent = tmp_path/'parent.osm'; parent.write_bytes(RAW)
    def changed(*args):
        parent.write_bytes(RAW + b'\n')
        return b'osmium test\n', b''
    monkeypatch.setattr(export, 'run', changed)
    with pytest.raises(export.ExportRefused, match='export_inputs_changed'):
        export.export_region(parent=parent, parent_sha256=export.identity(parent)['sha256'], output_parent=tmp_path,
                             bounds=BOUNDS, osmium=sys.executable)
    directory = next(tmp_path.glob('gh11-region-export-*'))
    assert (directory/'failure.json').exists() and not (directory/'export.json').exists()


@pytest.fixture
def osmium():
    tool = os.environ.get('GH11_OSMIUM_TOOL')
    if not tool:
        pytest.skip('Explicit Osmium test binary not supplied')
    return tool


def pbf(tmp_path, osmium, raw=RAW):
    source = tmp_path/'parent.osm'; source.write_bytes(raw)
    path = tmp_path/'parent.osm.pbf'
    subprocess.run([osmium, 'cat', str(source), '-o', str(path)], check=True, capture_output=True, timeout=10)
    return path


def test_real_pbf_export_proves_parentage_and_retains_complete_source(tmp_path, osmium):
    parent = pbf(tmp_path, osmium)
    original = parent.read_bytes()
    directory, report = export.export_region(parent=parent, parent_sha256=hashlib.sha256(original).hexdigest(),
        output_parent=tmp_path, bounds=BOUNDS, osmium=osmium)
    assert parent.read_bytes() == original
    assert report['parent_revalidated'] and report['relevant_parent_reference_closure']
    assert report['source_assessment']['source_contract'] == 'PASS_SOURCE_ONLY'
    assert report['source_assessment']['source_camera_records'] == 1
    assert report['source_assessment']['unresolved_source_camera_records'] == 0
    assert report['source_sha256'] == export.identity(directory/'source.osm')['sha256']
    export.check_closure(export.parse((directory/'source.osm').read_bytes()))
    assert json.loads((directory/'export.json').read_text()) == report
    assert report['routing_allowed'] is False and report['graph_import_performed'] is False
    assert directory.stat().st_mode & 0o777 == 0o700


def test_real_complete_way_escape_is_retained_but_not_accepted(tmp_path, osmium):
    parent = pbf(tmp_path, osmium)
    directory, report = export.export_region(parent=parent, parent_sha256=export.identity(parent)['sha256'],
        output_parent=tmp_path, bounds=[-.0001,-.0001,.0021,.0001], osmium=osmium)
    assert (directory/'source.osm').exists()
    assert report['source_assessment']['source_contract'] == 'BLOCKED'
    assert report['source_assessment']['reason'] == 'complete_way_geometry_crosses_requested_region'


def test_real_standalone_camera_blocks_source_readiness(tmp_path, osmium):
    raw = RAW.replace(b'<way id="10">', b'<node id="91" lat="0.00002" lon="0.001"><tag k="highway" v="speed_camera"/></node><way id="10">')
    parent = pbf(tmp_path, osmium, raw)
    _, report = export.export_region(parent=parent, parent_sha256=export.identity(parent)['sha256'],
        output_parent=tmp_path, bounds=BOUNDS, osmium=osmium)
    assert report['source_assessment']['source_contract'] == 'BLOCKED'
    assert report['source_assessment']['reason'] == 'source_camera_records_unresolved'


def test_way_camera_marker_blocks_source_screen(tmp_path):
    path = tmp_path/'source.osm'
    path.write_bytes(RAW.replace(b'v="residential"', b'v="speed_camera"', 1))
    report = export.screen(path, BOUNDS)
    assert report['source_contract'] == 'BLOCKED'
    assert report['unresolved_source_camera_records'] > 0


def test_nonconverging_parent_closure_never_emits_success_receipt(tmp_path, monkeypatch):
    import xml.etree.ElementTree as ET
    parent = tmp_path/'parent.osm'; parent.write_bytes(RAW)
    count = [0]
    def protocol(command, directory, timeout):
        operation = command[1]
        if operation == '--version': return b'osmium test\n', b''
        if operation == 'extract': return RAW, b''
        if operation == 'getid':
            source = Path(directory)/'source.osm'
            ids = Path(next(item.split('=',1)[1] for item in command if item.startswith('--id-file='))).read_text().splitlines()
            requested={(value[0],int(value[1:])) for value in ids}
            objects=export.parse(source.read_bytes())
            return export.pack({key:objects[key] for key in requested}), b''
        source = Path(next(item.split('=',1)[1] for item in command if item.startswith('--id-osm-file=')))
        count[0] += 1
        root = ET.Element('osm', version='0.6')
        relation = ET.SubElement(root, 'relation', id=str(600+count[0]))
        ET.SubElement(relation, 'member', type='node', ref='1', role='via')
        ET.SubElement(relation, 'tag', k='type', v='restriction')
        return ET.tostring(root), b''
    monkeypatch.setattr(export, 'run', protocol)
    with pytest.raises(export.ExportRefused, match='closure_round_limit'):
        export.export_region(parent=parent, parent_sha256=export.identity(parent)['sha256'], output_parent=tmp_path,
                             bounds=BOUNDS, osmium=sys.executable)
    assert count[0] == export.MAX_ROUNDS
    directory = next(tmp_path.glob('gh11-region-export-*'))
    assert (directory/'failure.json').exists() and not (directory/'export.json').exists()


def test_cli_failure_does_not_leak_parent_path(tmp_path):
    private = tmp_path/'private-operator-path.pbf'
    result = subprocess.run([sys.executable, '-m', 'prototypes.graphhopper11.region_export',
        '--parent', str(private), '--parent-sha256', '0'*64, '--output-parent', str(tmp_path),
        '--bounds', '0', '0', '.01', '.01'], capture_output=True, text=True, timeout=5)
    assert result.returncode == 1 and not result.stderr
    assert json.loads(result.stdout)['status'] == 'REFUSED_REGION_EXPORT'
    assert str(private) not in result.stdout


def test_real_referenced_device_outside_box_is_completed_without_scope_inflation(tmp_path, osmium):
    import xml.etree.ElementTree as ET
    root = ET.fromstring(RAW)
    root.extend(ET.fromstring('''<osm>
      <node id="100" lat="0" lon="0.003"/><node id="102" lat="0" lon="0.004"/>
      <node id="101" lat="0.00001" lon="0.0035"><tag k="highway" v="speed_camera"/></node>
      <way id="30"><nd ref="2"/><nd ref="100"/><nd ref="102"/><tag k="highway" v="residential"/><tag k="surface" v="asphalt"/></way>
      <relation id="600"><member type="way" ref="10" role="from"/><member type="node" ref="2" role="via"/><member type="way" ref="30" role="to"/><tag k="type" v="restriction"/><tag k="restriction" v="no_u_turn"/></relation>
      <relation id="601"><member type="node" ref="100" role="from"/><member type="node" ref="102" role="to"/><member type="node" ref="101" role="device"/><tag k="type" v="enforcement"/><tag k="enforcement" v="maxspeed"/></relation>
    </osm>'''))
    root[:] = sorted(root, key=lambda item: ('node way relation'.split().index(item.tag), int(item.get('id'))))
    parent = pbf(tmp_path, osmium, ET.tostring(root))
    events = []
    directory, report = export.export_region(parent=parent, parent_sha256=export.identity(parent)['sha256'],
        output_parent=tmp_path, bounds=BOUNDS, osmium=osmium, progress=events.append)
    objects = export.parse((directory/'source.osm').read_bytes())
    assert {('n',101), ('r',600), ('r',601)} <= set(objects)
    assert report['source_assessment']['source_camera_records'] == 2
    assert report['source_assessment']['search_geometry_inside_requested_bounds'] is False
    assert report['requested_bounds'] == BOUNDS and report['routing_allowed'] is False
    assert [event['state'] for event in events] == ['START','DONE'] * len(report['executions'])


def test_real_changed_child_refuses_success_receipt(tmp_path, osmium, monkeypatch):
    parent = pbf(tmp_path, osmium)
    original = export.screen
    def changed(path, bounds):
        report = original(path, bounds)
        path.write_bytes(path.read_bytes()+b'\n')
        return report
    monkeypatch.setattr(export, 'screen', changed)
    with pytest.raises(export.ExportRefused, match='exported_source_changed'):
        export.export_region(parent=parent, parent_sha256=export.identity(parent)['sha256'], output_parent=tmp_path,
                             bounds=BOUNDS, osmium=osmium)
    assert not list(tmp_path.glob('gh11-region-export-*/export.json'))


@pytest.mark.parametrize('mode,code,signal_name', [('exit',42,None), ('signal',-15,'SIGTERM')])
def test_empty_stderr_failure_retains_exit_status(tmp_path, mode, code, signal_name):
    program = 'raise SystemExit(42)' if mode == 'exit' else 'import os,signal; os.kill(os.getpid(),signal.SIGTERM)'
    with pytest.raises(export.ExportRefused, match='osmium_failed_or_resource_limit'):
        export.run([sys.executable,'-c',program], tmp_path, 5)
    report = json.loads((tmp_path/'last-process.json').read_text())
    assert report['returncode'] == report['observed_returncode_before_cleanup'] == code
    assert report['termination_signal'] == signal_name
    assert type(report['pid']) is int and report['pid'] != os.getpid()
    assert report['started_at_epoch'] > 0 and report['finished_at_epoch'] > 0
    assert report['stderr_bytes'] == 0 and report['controller_reason'] is None
    assert report['oom_verified'] is False


def test_controller_timeout_is_not_reported_as_external_oom(tmp_path):
    with pytest.raises(export.ExportRefused, match='process_timeout'):
        export.run([sys.executable,'-c','import time; time.sleep(10)'], tmp_path, .1)
    report = json.loads((tmp_path/'last-process.json').read_text())
    assert report['controller_reason'] == 'process_timeout'
    assert report['cleanup_signal_sent'] is True and report['termination_signal'] == 'SIGKILL'
    assert report['oom_verified'] is False


def test_child_core_dumps_disabled_without_relaxing_existing_limits(tmp_path):
    stdout,_ = export.run([sys.executable,'-c',
        'import resource,json; print(json.dumps([resource.getrlimit(v) for v in (resource.RLIMIT_CORE,resource.RLIMIT_AS,resource.RLIMIT_CPU)]))'],tmp_path,5)
    assert json.loads(stdout) == [[0,0],[2*1024**3,2*1024**3],[120,120]]


def test_command_failure_diagnostic_reaches_failure_receipt(tmp_path, monkeypatch):
    parent=tmp_path/'parent.osm'; parent.write_bytes(RAW)
    original=export.run
    def failure(command,directory,timeout):
        if command[1] == '--version': return b'osmium test\n',b''
        return original([sys.executable,'-c','raise SystemExit(23)'],directory,timeout)
    monkeypatch.setattr(export,'run',failure)
    with pytest.raises(export.ExportRefused) as error:
        export.export_region(parent=parent,parent_sha256=export.identity(parent)['sha256'],output_parent=tmp_path,
                             bounds=BOUNDS,osmium=sys.executable)
    directory=next(tmp_path.glob('gh11-region-export-*'))
    failure=json.loads((directory/'failure.json').read_text())
    assert failure['process_diagnostic']['returncode'] == 23
    assert error.value.diagnostic == failure['process_diagnostic']
    assert not (directory/'export.json').exists()


def test_child_uses_one_allowed_cpu_and_fixed_pool_without_changing_parent(tmp_path, monkeypatch):
    before = os.sched_getaffinity(0)
    monkeypatch.setenv('OSMIUM_POOL_THREADS','99')
    stdout,_ = export.run([sys.executable,'-c',
        'import os,json; print(json.dumps({"cpus":sorted(os.sched_getaffinity(0)),"pool":os.environ.get("OSMIUM_POOL_THREADS")}))'],tmp_path,5)
    child = json.loads(stdout)
    assert child == {'cpus':[min(before)],'pool':'1'}
    assert os.sched_getaffinity(0) == before
    record = json.loads((tmp_path/'last-process.json').read_text())
    assert record['child_cpu_affinity'] == child['cpus']
    assert record['child_affinity_verified_at_exec'] is True
    assert record['child_cpu_seconds'] == 120 and record['child_address_space_bytes'] == 2*1024**3


def test_unavailable_affinity_refuses_without_unbounded_fallback(tmp_path, monkeypatch):
    monkeypatch.delattr(export.os,'sched_getaffinity')
    launch = Mock(side_effect=AssertionError('no unbounded subprocess permitted'))
    monkeypatch.setattr(export.subprocess,'Popen',launch)
    with pytest.raises(export.ExportRefused, match='cpu_affinity_unavailable'):
        export.run([sys.executable,'-c','pass'],tmp_path,5)
    launch.assert_not_called()
    record = json.loads((tmp_path/'last-process.json').read_text())
    assert record['controller_reason'] == 'cpu_affinity_unavailable' and record['returncode'] is None
    assert record['child_affinity_verified_at_exec'] is False


@pytest.mark.parametrize('bounds', [BOUNDS,[-.0001,-.0001,.0021,.0001]])
def test_real_one_pass_selection_preserves_final_completed_snapshot(tmp_path, osmium, monkeypatch, bounds):
    parent=pbf(tmp_path,osmium)
    options=dict(parent=parent,parent_sha256=export.identity(parent)['sha256'],output_parent=tmp_path,
                 bounds=bounds,osmium=osmium)
    current,current_report=export.export_region(**options)
    original=export.run
    def two_pass(command,directory,timeout):
        if len(command)>1 and command[1]=='extract':
            command=[arg.replace('--strategy=simple','--strategy=complete_ways') for arg in command]
        return original(command,directory,timeout)
    monkeypatch.setattr(export,'run',two_pass)
    baseline,baseline_report=export.export_region(**options)
    assert (current/'source.osm').read_bytes() == (baseline/'source.osm').read_bytes()
    assert current_report['source_sha256'] == baseline_report['source_sha256']
    assert current_report['source_assessment'] == baseline_report['source_assessment']
    export.check_closure(export.parse((current/'source.osm').read_bytes()))
    assert current_report['routing_allowed'] is False


def test_real_unsupported_camera_ancestor_cannot_hide_behind_route_relation(tmp_path, osmium, monkeypatch):
    import xml.etree.ElementTree as ET
    root=ET.fromstring(RAW)
    root.extend(ET.fromstring('''<osm>
      <relation id="999"><member type="relation" ref="1000" role="device"/><tag k="type" v="enforcement"/><tag k="enforcement" v="maxspeed"/></relation>
      <relation id="1000"><member type="way" ref="10" role=""/><tag k="type" v="route"/><tag k="route" v="bus"/></relation>
    </osm>'''))
    root[:]=sorted(root,key=lambda item:('node way relation'.split().index(item.tag),int(item.get('id'))))
    parent=pbf(tmp_path,osmium,ET.tostring(root))
    options=dict(parent=parent,parent_sha256=export.identity(parent)['sha256'],output_parent=tmp_path,bounds=BOUNDS,osmium=osmium)
    directory,report=export.export_region(**options)
    objects=export.parse((directory/'source.osm').read_bytes())
    assert {('r',999),('r',1000)} <= set(objects)
    assert report['source_assessment']['source_contract'] == 'BLOCKED'
    assert report['source_assessment']['unresolved_source_camera_records'] > 0
    original=export.run
    def two_pass(command,working,timeout):
        return original([arg.replace('--strategy=simple','--strategy=complete_ways') for arg in command],working,timeout)
    monkeypatch.setattr(export,'run',two_pass)
    baseline,other=export.export_region(**options)
    assert report['source_sha256'] == other['source_sha256']
    assert (baseline/'source.osm').read_bytes() == (directory/'source.osm').read_bytes()


def test_typed_completion_handles_nested_cycles_and_reuses_only_checked_definitions():
    import copy
    import xml.etree.ElementTree as ET
    parent=export.parse(RAW)
    relation=parent[('r',500)]
    ET.SubElement(relation,'member',type='relation',ref='501',role='context')
    ET.SubElement(relation,'member',type='way',ref='10',role='context')
    parent[('r',501)]=ET.fromstring('<relation id="501"><member type="relation" ref="500" role="context"/></relation>')
    initial={('r',500):copy.deepcopy(parent[('r',500)])}
    calls=[]
    def fetch(keys):
        assert len({key[0] for key in keys}) == 1
        calls.append(set(keys))
        return {key:copy.deepcopy(parent[key]) for key in keys}
    checked={}
    result=export.complete_references(initial,fetch,checked)
    export.check_closure(result)
    assert {('r',500),('r',501),('w',10),('n',1),('n',2),('n',4),('n',90)} == set(result)
    assert [next(iter(keys))[0] for keys in calls] == ['r','r','w','n']
    before=len(calls)
    assert set(export.complete_references(result,fetch,checked)) == set(result)
    assert len(calls) == before
    changed=copy.deepcopy(result); changed[('n',1)].set('lat','1')
    with pytest.raises(export.ExportRefused,match='referenced_object_disagreement'):
        export.complete_references(changed,fetch,checked)


@pytest.mark.parametrize('fault',['missing','extra','changed'])
def test_typed_lookup_must_match_every_requested_object(fault):
    import copy
    initial=export.parse(RAW)
    def fetch(keys):
        result={key:copy.deepcopy(initial[key]) for key in keys}
        if fault=='missing': result.pop(next(iter(result)))
        elif fault=='extra': result[('n',1)]=copy.deepcopy(initial[('n',1)])
        else: result[next(iter(result))].set('version','99')
        return result
    with pytest.raises(export.ExportRefused):
        export.complete_references(initial,fetch)


@pytest.mark.parametrize('bounds',[BOUNDS,[-.0001,-.0001,.0021,.0001]])
def test_real_typed_completion_matches_recursive_getid(tmp_path,osmium,monkeypatch,bounds):
    parent=pbf(tmp_path,osmium)
    options=dict(parent=parent,parent_sha256=export.identity(parent)['sha256'],output_parent=tmp_path,bounds=bounds,osmium=osmium)
    current,report=export.export_region(**options)
    def recursive(objects,fetch,verified=None):
        path=tmp_path/'recursive-selector.osm'; path.write_bytes(export.pack(objects))
        output,_=export.run([osmium,'getid','--no-progress','--add-referenced','--id-osm-file='+str(path),
                             '--output-format=osm',str(parent)],tmp_path,120)
        result=export.parse(output)
        export.check_closure(result)
        return result
    monkeypatch.setattr(export,'complete_references',recursive)
    baseline,other=export.export_region(**options)
    assert (current/'source.osm').read_bytes() == (baseline/'source.osm').read_bytes()
    assert report['source_sha256'] == other['source_sha256']
    typed=[row for row in report['executions'] if row['operation']=='getid']
    assert {row['reference_type'] for row in typed} == {'node','way','relation'}
    assert len(typed) == report['reference_passes'] <= export.MAX_REFERENCE_PASSES


def test_reference_pass_budget_refuses_without_partial_receipt(tmp_path,osmium,monkeypatch):
    parent=pbf(tmp_path,osmium)
    monkeypatch.setattr(export,'MAX_REFERENCE_PASSES',1)
    with pytest.raises(export.ExportRefused,match='reference_pass_budget'):
        export.export_region(parent=parent,parent_sha256=export.identity(parent)['sha256'],output_parent=tmp_path,
                             bounds=BOUNDS,osmium=osmium)
    assert not list(tmp_path.glob('gh11-region-export-*/export.json'))


def test_snapshot_serialization_preserves_objects_independent_of_xml_formatting():
    first=b'<osm version="0.6"><node id="1" lon="0" lat="0"/></osm>'
    second=b'<osm version="0.6">\n  <node lat="0" id="1" lon="0" />\n</osm>'
    assert export.pack(export.parse(first)) == export.pack(export.parse(second))
    with pytest.raises(export.ExportRefused,match='xml_object_text_unsupported'):
        export.parse(b'<osm version="0.6"><node id="1">discarded text</node></osm>')


@pytest.mark.parametrize('unknown_camera', [False, True])
def test_two_bounds_screen_preserves_full_camera_inventory(tmp_path, unknown_camera):
    path = tmp_path / 'source.osm'
    raw = RAW
    if unknown_camera:
        raw = raw.replace(b'</osm>', b'<node id="999" lat="0.1" lon="0.1"><tag k="highway" v="speed_camera"/></node></osm>')
    path.write_bytes(raw)
    selection = [-.0001,-.0001,.0015,.0011]
    inner = [0,0,.001,.001]
    receipt = tmp_path / 'export.json'
    receipt.write_text(json.dumps(dict(schema=1, status='RETAINED_REGION_EXPORT',
        source_sha256=hashlib.sha256(raw).hexdigest(), parent_sha256='b'*64,
        requested_bounds=selection, parent_revalidated=True,
        relevant_parent_reference_closure=True,
        initial_selection='simple_one_pass_then_verified_full_reference_completion')))
    result = export.screen(path, selection, route_bounds=inner, export_receipt=receipt,
        export_receipt_sha256=hashlib.sha256(receipt.read_bytes()).hexdigest())
    assert result['search_geometry_inside_requested_bounds'] is False
    assert result['source_camera_records'] == (2 if unknown_camera else 1)
    if unknown_camera:
        assert result['reason'] == 'source_camera_records_unresolved'
        assert result['source_contract'] == 'BLOCKED'
    else:
        assert result['source_contract'] == 'PASS_SOURCE_ONLY'
        assert result['export_evidence']['selection_bounds'] == selection


@pytest.mark.parametrize('kind', ['way', 'node', 'relation'])
def test_screen_and_associator_share_one_marker_inventory(tmp_path, kind):
    import xml.etree.ElementTree as ET
    from prototypes.graphhopper11 import camera_association, surface_policy
    tree = ET.fromstring(RAW)
    if kind == 'way':
        marker = tree.find('./way[@id="20"]')
    else:
        marker = ET.SubElement(tree, kind, id='999',
            **(dict(lat='0.00002', lon='0.001') if kind == 'node' else {}))
    # Multiple hints on one unsupported object still produce just one row.
    ET.SubElement(marker, 'tag', k='type', v='enforcement')
    ET.SubElement(marker, 'tag', k='enforcement', v='unsupported')
    path = tmp_path / 'source.osm'
    path.write_bytes(ET.tostring(tree))
    rows, _ = camera_association.source_relations(surface_policy.load_source(path, export.identity(path)['sha256']))
    report = export.screen(path, BOUNDS)
    assert len(rows) == report['source_camera_records'] == 2
    assert report['unresolved_source_camera_records'] == 1
    assert report['reason'] == 'source_camera_records_unresolved'
