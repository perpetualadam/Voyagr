"""Operator-only retained OSM region export; no imports, listener or routing authority."""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import resource
import selectors
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

MAX_BYTES = 2 * 1024 * 1024
MAX_OBJECTS = 8192
MAX_ROUNDS = 3
MAX_REFERENCE_PASSES = 12
_LOADED_VERSION = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


class ExportRefused(ValueError):
    pass


def identity(path):
    path = Path(path)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise ExportRefused('regular_input_required')
    fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0))
    with os.fdopen(fd, 'rb') as stream:
        current = os.fstat(stream.fileno())
        if not stat.S_ISREG(current.st_mode) or (current.st_dev, current.st_ino) != (info.st_dev, info.st_ino):
            raise ExportRefused('input_replaced')
        sha = hashlib.file_digest(stream, 'sha256').hexdigest()
    after = path.lstat()
    fields = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns)
    if fields(info) != fields(after):
        raise ExportRefused('input_changed')
    return dict(sha256=sha, metadata=fields(after))


def parse(raw):
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ExportRefused('xml_budget_or_declaration')
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        raise ExportRefused('xml_contract') from None
    if '\x00' in text or '<!DOCTYPE' in text.upper() or '<!ENTITY' in text.upper():
        raise ExportRefused('xml_budget_or_declaration')
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        raise ExportRefused('xml_contract') from None
    if root.tag != 'osm' or root.get('version') != '0.6' or len(root) > MAX_OBJECTS or sum(1 for _ in root.iter()) > 100000:
        raise ExportRefused('xml_contract')
    if any(value is not None and value.strip() for item in root.iter() for value in (item.text, item.tail)):
        raise ExportRefused('xml_object_text_unsupported')
    objects = {}
    for item in root:
        if item.tag == 'bounds':
            continue
        if (item.tag not in ('node', 'way', 'relation') or not re.fullmatch(r'[1-9][0-9]{0,18}', item.get('id', ''))
                or item.get('visible') == 'false'):
            raise ExportRefused('object_contract')
        allowed = {'node': {'tag'}, 'way': {'tag', 'nd'}, 'relation': {'tag', 'member'}}[item.tag]
        if any(child.tag not in allowed for child in item) or len(item) > 10000:
            raise ExportRefused('object_contract')
        key = item.tag[0], int(item.get('id'))
        if key in objects:
            raise ExportRefused('duplicate_object')
        tags(item)  # Validate duplicate/malformed tags before filtering anything.
        objects[key] = copy.deepcopy(item)
    return objects


def tags(item):
    result = {}
    for child in item.findall('tag'):
        key, value = child.get('k'), child.get('v')
        if not key or not isinstance(value, str) or key in result or len(key) > 256 or len(value) > 4096:
            raise ExportRefused('tag_contract')
        result[key] = value
    return result


def relevant(item):
    values = tags(item)
    marker = any(key.split(':')[0] in ('enforcement', 'restriction') for key in values) or values.get('type') == 'enforcement'
    return (item.tag == 'node' or item.tag == 'way' and ('highway' in values or 'railway' in values or marker)
            or item.tag == 'relation' and (values.get('type') in ('enforcement', 'restriction') or marker or values.get('highway') == 'speed_camera'))


def pack(objects):
    root = ET.Element('osm', version='0.6', generator='voyagr-observed-region-export')
    for key in sorted(objects, key=lambda key: ('nwr'.index(key[0]), key[1])):
        item = copy.deepcopy(objects[key])
        for element in item.iter():
            element.text = None
            element.tail = None
            attributes = sorted(element.attrib.items())
            element.attrib.clear()
            element.attrib.update(attributes)
        root.append(item)
    raw = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    if len(raw) > MAX_BYTES or len(objects) > MAX_OBJECTS:
        raise ExportRefused('retained_source_budget')
    return raw


def object_signature(item):
    return (item.tag, sorted(item.attrib.items()), [(child.tag, sorted(child.attrib.items())) for child in item])


def references(item):
    found = set()
    for child in item:
        if child.tag == 'nd':
            kind, ref = 'n', child.get('ref')
        elif child.tag == 'member':
            kind = {'node':'n', 'way':'w', 'relation':'r'}.get(child.get('type'))
            ref = child.get('ref')
        else:
            continue
        if kind is None or not isinstance(ref, str) or not re.fullmatch(r'[1-9][0-9]{0,18}', ref):
            raise ExportRefused('reference_closure_incomplete')
        found.add((kind, int(ref)))
    return found


def check_closure(objects):
    if any(key not in objects for item in objects.values() for key in references(item)):
        raise ExportRefused('reference_closure_incomplete')


def complete_references(objects, fetch, verified=None):
    """Complete relations, then ways/nodes using single-type, nonrecursive reads.

    verified is private to one export of the same revalidated parent. No file,
    previous attempt or request can supply cached definitions to the CLI.
    """
    verified = {} if verified is None else verified
    completed = copy.deepcopy(objects)

    def retrieve(keys):
        if len(set(completed) | keys) > MAX_OBJECTS:
            raise ExportRefused('reference_object_budget')
        for kind in 'rwn':
            selected = {key for key in keys if key[0] == kind}
            missing = selected - set(verified)
            if missing:
                received = fetch(missing)
                if set(received) != missing:
                    raise ExportRefused('referenced_object_missing_or_unexpected')
                verified.update(copy.deepcopy(received))
            for key in selected:
                if key in completed and object_signature(completed[key]) != object_signature(verified[key]):
                    raise ExportRefused('referenced_object_disagreement')
                completed[key] = copy.deepcopy(verified[key])
        pack(completed)  # Keep the existing byte/object bounds at each stage.

    pending = {key for key in completed if key[0] == 'r'}
    while pending:
        retrieve(pending)
        pending = {key for item in completed.values() if item.tag == 'relation'
                   for key in references(item) if key[0] == 'r' and key not in completed}
    way_keys = {key for key in completed if key[0] == 'w'}
    way_keys.update(key for item in completed.values() if item.tag == 'relation' for key in references(item) if key[0] == 'w')
    retrieve(way_keys)
    node_keys = {key for key in completed if key[0] == 'n'}
    node_keys.update(key for item in completed.values() for key in references(item) if key[0] == 'n')
    retrieve(node_keys)
    check_closure(completed)
    return completed


def child_limits(cpu):
    os.sched_setaffinity(0, {cpu})
    if os.sched_getaffinity(0) != {cpu}:
        raise RuntimeError('child_cpu_affinity_failed')
    os.nice(10)
    resource.setrlimit(resource.RLIMIT_AS, (2 * 1024**3, 2 * 1024**3))
    resource.setrlimit(resource.RLIMIT_CPU, (120, 120))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def run(command, directory, timeout):
    process = None
    buffers = {'stdout':bytearray(), 'stderr':bytearray()}
    started = time.monotonic()
    started_epoch = time.time()
    before_usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    controller_reason = None
    observed_returncode = None
    cleanup_signal_sent = False
    cpu = None
    try:
        if not hasattr(os, 'sched_getaffinity') or not hasattr(os, 'sched_setaffinity'):
            controller_reason = 'cpu_affinity_unavailable'
            raise ExportRefused(controller_reason)
        allowed = os.sched_getaffinity(0)
        if not allowed:
            controller_reason = 'cpu_affinity_unavailable'
            raise ExportRefused(controller_reason)
        cpu = min(allowed)
        process = subprocess.Popen(command, cwd=directory, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, preexec_fn=lambda: child_limits(cpu),
            env={'PATH':os.defpath, 'LANG':'C.UTF-8', 'TZ':'UTC', 'HOME':str(directory), 'TMPDIR':str(directory), 'OSMIUM_POOL_THREADS':'1'})
        deadline = started + timeout
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ, 'stdout')
            selector.register(process.stderr, selectors.EVENT_READ, 'stderr')
            while selector.get_map():
                if time.monotonic() >= deadline:
                    controller_reason = 'process_timeout'
                    raise ExportRefused(controller_reason)
                for key, _ in selector.select(min(.2, max(0, deadline-time.monotonic()))):
                    chunk = os.read(key.fd, 65536)
                    if not chunk:
                        selector.unregister(key.fileobj)
                    else:
                        buffers[key.data].extend(chunk)
                        if len(buffers[key.data]) > (MAX_BYTES if key.data == 'stdout' else 65536):
                            controller_reason = 'process_output_budget'
                            raise ExportRefused(controller_reason)
            process.wait(timeout=max(.01, deadline-time.monotonic()))
        observed_returncode = process.returncode
        if process.returncode != 0:
            raise ExportRefused('osmium_failed_or_resource_limit')
        return bytes(buffers['stdout']), bytes(buffers['stderr'])
    except subprocess.TimeoutExpired:
        controller_reason = 'process_timeout'
        raise ExportRefused(controller_reason) from None
    except (OSError, subprocess.SubprocessError):
        controller_reason = 'process_start_or_transport_failed'
        raise ExportRefused(controller_reason) from None
    finally:
        if process is not None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
                cleanup_signal_sent = True
            except ProcessLookupError:
                pass
            process.wait()
            process.stdout.close(); process.stderr.close()
        usage = resource.getrusage(resource.RUSAGE_CHILDREN)
        returncode = process.returncode if process is not None else None
        termination_signal = None
        if returncode is not None and returncode < 0:
            try:
                termination_signal = signal.Signals(-returncode).name
            except ValueError:
                termination_signal = 'UNKNOWN_SIGNAL'
        reference_type = next((arg.split('=',1)[1] for arg in command
                               if arg.startswith('--default-type=') and arg.split('=',1)[1] in ('node','way','relation')), None)
        operation = command[1] if len(command) > 1 and command[1] in ('--version','extract','getparents','getid') else 'subprocess'
        diagnostic = dict(operation=operation, reference_type=reference_type, pid=process.pid if process is not None else None,
            started_at_epoch=started_epoch, finished_at_epoch=time.time(), returncode=returncode,
            observed_returncode_before_cleanup=observed_returncode, termination_signal=termination_signal,
            controller_reason=controller_reason, cleanup_signal_sent=cleanup_signal_sent,
            elapsed_s=round(time.monotonic()-started, 6), stdout_bytes=len(buffers['stdout']),
            stderr_bytes=len(buffers['stderr']),
            child_user_cpu_s=round(usage.ru_utime-before_usage.ru_utime, 6),
            child_system_cpu_s=round(usage.ru_stime-before_usage.ru_stime, 6),
            children_cumulative_maxrss=usage.ru_maxrss,
            maxrss_units='KiB_on_Linux_cumulative_not_per_command', oom_verified=False,
            child_address_space_bytes=2*1024**3, child_cpu_seconds=120, child_core_bytes=0,
            child_cpu_affinity=[cpu] if cpu is not None else [],
            child_affinity_verified_at_exec=process is not None, osmium_pool_threads=1)
        (Path(directory)/'last-process.stderr').write_bytes(bytes(buffers['stderr'][:65536]))
        (Path(directory)/'last-process.json').write_text(json.dumps(diagnostic, sort_keys=True))


def screen(path, bounds, *, route_bounds=None, export_receipt=None, export_receipt_sha256=None):
    from prototypes.graphhopper11 import camera_association, crossing_association, surface_policy, surface_routing
    from prototypes.graphhopper11.surface_routing import source_geometry
    from prototypes.graphhopper11 import regional_bounds
    from prototypes.graphhopper11.refusal import Refused
    modules = (camera_association, crossing_association, surface_policy, surface_routing, regional_bounds)
    validators = {module.__name__:identity(module.__file__)['sha256'] for module in modules}
    result = dict(source_validator_sha256=validators, source_contract='BLOCKED', reason=None, source_camera_records=None,
                  unresolved_source_camera_records=None, search_geometry_inside_requested_bounds=False)
    try:
        evidence = None
        if route_bounds is not None:
            evidence = regional_bounds.export_evidence(export_receipt, export_receipt_sha256,
                identity(path)['sha256'], bounds, route_bounds)
        elif export_receipt is not None or export_receipt_sha256 is not None:
            raise Refused('regional_export_evidence_invalid')
        snapshot = surface_policy.load_source(path, identity(path)['sha256'])
        rows, signals = camera_association.source_relations(snapshot)
        geometry = source_geometry(snapshot)
        # Unsupported way-level camera markers must not disappear through the
        # node/relation-specific association parser.
        objects = parse(path.read_bytes())
        unsupported_ways = sum((item.tag == 'way' and (tags(item).get('highway') == 'speed_camera'
            or tags(item).get('type') == 'enforcement'
            or any(key.split(':')[0] == 'enforcement' for key in tags(item))))
            or (item.tag == 'node' and tags(item).get('type') == 'enforcement')
            or (item.tag == 'relation' and tags(item).get('highway') == 'speed_camera'
                and tags(item).get('type') != 'enforcement'
                and not any(key.split(':')[0] == 'enforcement' for key in tags(item))) for item in objects.values())
        unresolved = sum(row['status'] != 'SOURCE_EXPLICIT_ENFORCEMENT_ROLES' for row in rows) + unsupported_ways
        west, south, east, north = bounds
        inside = all(west <= point[0]/1e7 <= east and south <= point[1]/1e7 <= north for points in geometry.values() for point in points)
        result.update(source_camera_records=len(rows) + unsupported_ways,
            unresolved_source_camera_records=unresolved, ordinary_signal_count=len(signals),
            search_geometry_inside_requested_bounds=inside,
            source_camera_categories=sorted({row['category'] for row in rows if row['category'] is not None}))
        if evidence is not None:
            result.update(export_evidence=evidence, route_bounds=route_bounds)
        if not inside and evidence is None:
            result['reason'] = 'complete_way_geometry_crosses_requested_region'
        elif unresolved:
            result['reason'] = 'source_camera_records_unresolved'
        elif not rows:
            result['reason'] = 'camera_absence_not_accepted'
        elif any(key[0] == 'w' and key[1] > 2147483647 for key in objects):
            result['reason'] = 'native_way_identifier_budget'
        else:
            result.update(source_contract='PASS_SOURCE_ONLY', reason=None)
        if evidence is not None:
            if regional_bounds.export_evidence(export_receipt, export_receipt_sha256,
                    snapshot.source_version, bounds, route_bounds) != evidence:
                raise Refused('regional_export_evidence_invalid')
    except (surface_policy.SurfaceRefused, ExportRefused, Refused) as error:
        result['reason'] = str(error)
    if {module.__name__:identity(module.__file__)['sha256'] for module in modules} != validators:
        raise ExportRefused('source_validator_changed')
    return result


def export_region(*, parent, parent_sha256, output_parent, bounds, osmium=None, progress=None):
    if (not isinstance(parent_sha256, str) or re.fullmatch(r'[0-9a-f]{64}', parent_sha256) is None or
            not isinstance(bounds, list) or len(bounds) != 4 or
            any(type(value) not in (int, float) or not math.isfinite(value) for value in bounds) or
            not -180 <= bounds[0] < bounds[2] <= 180 or not -90 <= bounds[1] < bounds[3] <= 90 or
            bounds[2]-bounds[0] > .05 or bounds[3]-bounds[1] > .05):
        raise ExportRefused('export_input_contract')
    parent = Path(parent).absolute()
    original = identity(parent)
    if original['sha256'] != parent_sha256:
        raise ExportRefused('parent_checksum_mismatch')
    tool = Path(shutil.which(osmium or 'osmium') or osmium or 'osmium').resolve(strict=True)
    tool_identity, observer = identity(tool), identity(__file__)
    if observer['sha256'] != _LOADED_VERSION:
        raise ExportRefused('loaded_observer_changed')
    directory = Path(tempfile.mkdtemp(prefix='gh11-region-export-', dir=output_parent))
    started = time.monotonic()
    executions = []
    verified = {}
    reference_passes = 0
    def invoke(args):
        # Parent/binary bytes are rechecked at completion; metadata is also
        # compared before each command by identity (including ctime/inode).
        if identity(parent) != original or identity(tool) != tool_identity or identity(__file__) != observer:
            raise ExportRefused('export_inputs_changed')
        remaining = 600 - (time.monotonic()-started)
        if remaining <= 0:
            raise ExportRefused('export_total_budget')
        if progress is not None:
            progress(dict(operation=args[0], reference_type=next((arg.split('=',1)[1] for arg in args if arg.startswith('--default-type=')), None), state='START', command=len(executions)+1))
        before = time.monotonic()
        stdout, stderr = run([str(tool), *args], directory, min(120, remaining))
        (directory/f'command-{len(executions)+1}.stderr').write_bytes(stderr)
        executions.append(dict(operation=args[0], reference_type=next((arg.split('=',1)[1] for arg in args if arg.startswith('--default-type=')), None), seconds=round(time.monotonic()-before, 6),
            stdout_sha256=hashlib.sha256(stdout).hexdigest(), stderr_sha256=hashlib.sha256(stderr).hexdigest()))
        if progress is not None:
            progress(dict(operation=args[0], reference_type=executions[-1]['reference_type'], state='DONE', seconds=executions[-1]['seconds']))
        return stdout
    try:
        version_raw = invoke(['--version'])
        raw = invoke(['extract', '--no-progress', '--strategy=simple',
            '--bbox=' + ','.join(str(value) for value in bounds), '--output-format=osm', str(parent)])
        all_initial = parse(raw)
        objects = {key:item for key,item in all_initial.items() if relevant(item)}
        ancestry = {key[1] for key in all_initial if key[0] == 'r'}
        if not any(key[0] == 'w' for key in objects):
            raise ExportRefused('no_selected_ways')
        source = directory / 'source.osm'
        def fetch(keys):
            nonlocal reference_passes
            if reference_passes >= MAX_REFERENCE_PASSES:
                raise ExportRefused('reference_pass_budget')
            reference_passes += 1
            kinds = {key[0] for key in keys}
            if len(kinds) != 1 or not kinds <= {'n','w','r'}:
                raise ExportRefused('reference_type_contract')
            kind = next(iter(kinds))
            lookup = directory / ('lookup-' + kind + '.ids')
            lookup.write_text(''.join(prefix+str(value)+'\n' for prefix,value in sorted(keys)))
            return parse(invoke(['getid', '--no-progress', '--id-file=' + str(lookup),
                '--default-type=' + {'n':'node','w':'way','r':'relation'}[kind],
                '--output-format=osm', str(parent)]))
        ancestry_path = directory / 'relation-ancestry.ids'
        for round_number in range(1, MAX_ROUNDS+1):
            before_keys = set(objects)
            before_ancestry = set(ancestry)
            ancestry_path.write_text(''.join('r'+str(key)+'\n' for key in sorted(ancestry)))
            source.write_bytes(pack(objects))
            parents = parse(invoke(['getparents', '--no-progress', '--id-osm-file=' + str(source),
                                   '--id-file=' + str(ancestry_path), '--output-format=osm', str(parent)]))
            for key, item in parents.items():
                if item.tag == 'relation':
                    ancestry.add(key[1])
                if item.tag == 'relation' and relevant(item):
                    if key in objects and object_signature(objects[key]) != object_signature(item):
                        raise ExportRefused('parent_object_disagreement')
                    objects[key] = item
            if len(ancestry) > MAX_OBJECTS:
                raise ExportRefused('relation_ancestry_budget')
            source.write_bytes(pack(objects))
            completed = complete_references(objects, fetch, verified)
            if any(key not in completed or object_signature(value) != object_signature(completed[key]) for key,value in objects.items()):
                raise ExportRefused('referenced_object_disagreement')
            check_closure(completed)
            objects = completed
            ancestry.update(key[1] for key in objects if key[0] == 'r')
            if len(ancestry) > MAX_OBJECTS:
                raise ExportRefused('relation_ancestry_budget')
            if set(objects) == before_keys and ancestry == before_ancestry:
                break
        else:
            raise ExportRefused('relevant_parent_closure_round_limit')
        source.write_bytes(pack(objects))
        final_source = identity(source)
        assessment = screen(source, bounds)
        if identity(source) != final_source:
            raise ExportRefused('exported_source_changed')
        if identity(parent) != original or identity(tool) != tool_identity or identity(__file__) != observer:
            raise ExportRefused('export_inputs_changed')
        report = dict(schema=1, status='RETAINED_REGION_EXPORT', parent_sha256=parent_sha256,
            source_sha256=final_source['sha256'], requested_bounds=bounds,
            initial_selection='simple_one_pass_then_verified_full_reference_completion',
            reference_completion='single_type_getid_passes_private_per_export_definitions',
            source_serialization='sorted_attributes_without_formatting_whitespace',
            reference_passes=reference_passes, verified_object_count=len(verified),
            parent_revalidated=True, relevant_parent_reference_closure=True, closure_rounds=round_number,
            relation_ancestry_count=len(ancestry), relation_ancestry_sha256=identity(ancestry_path)['sha256'],
            counts={name:sum(key[0] == kind for key in objects) for name,kind in [('nodes','n'),('ways','w'),('relations','r')]},
            filtering='all_extracted_nodes_road_rail_ways_enforcement_restriction_relations_plus_full_reference_closure',
            osmium_sha256=tool_identity['sha256'], osmium_version=version_raw.decode(errors='replace').splitlines()[0][:128],
            observer_sha256=observer['sha256'], executions=executions, source_assessment=assessment,
            limits=dict(closure_rounds=MAX_ROUNDS, reference_passes=MAX_REFERENCE_PASSES, source_bytes=MAX_BYTES, retained_objects=MAX_OBJECTS,
                        command_wall_seconds=120, overall_wall_seconds=600, child_address_space_bytes=2*1024**3,
                        child_cpu_seconds=120, child_nice_increment=10, child_core_bytes=0,
                        child_cpu_affinity_count=1, osmium_pool_threads=1),
            native_association_verified=False, graph_import_performed=False, routing_allowed=False,
            navigation_allowed=False, physical_coverage='UNVERIFIED', production_migration='NO_GO')
        (directory/'export.json').write_text(json.dumps(report, sort_keys=True, indent=2))
        source.chmod(0o400)
        return directory, report
    except Exception as error:
        diagnostic_path = directory/'last-process.json'
        diagnostic = json.loads(diagnostic_path.read_text()) if diagnostic_path.is_file() else None
        if isinstance(error, ExportRefused):
            error.diagnostic = diagnostic
        (directory/'failure.json').write_text(json.dumps(dict(status='REFUSED_REGION_EXPORT', error_type=type(error).__name__,
            reason=str(error) if isinstance(error, ExportRefused) else 'export_failed', routing_allowed=False,
            process_diagnostic=diagnostic)))
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent', type=Path, required=True)
    parser.add_argument('--parent-sha256', required=True)
    parser.add_argument('--output-parent', type=Path, required=True)
    parser.add_argument('--bounds', nargs=4, type=float, required=True)
    args = parser.parse_args()
    try:
        directory, report = export_region(parent=args.parent, parent_sha256=args.parent_sha256,
                                          output_parent=args.output_parent, bounds=args.bounds,
                                          progress=lambda row: print(json.dumps(row), file=sys.stderr, flush=True))
    except Exception as error:
        print(json.dumps(dict(status='REFUSED_REGION_EXPORT', error_type=type(error).__name__,
            reason=str(error) if isinstance(error, ExportRefused) else 'export_failed', navigation_allowed=False,
            production_migration='NO_GO', process_diagnostic=getattr(error, 'diagnostic', None))))
        return 1
    summary = {key:value for key,value in report.items() if key != 'executions'}
    summary['retained_directory'] = str(directory)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
