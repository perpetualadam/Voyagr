"""Selected-source/retained-graph camera diagnostic; no import or routing authority."""
import copy
import json
from pathlib import Path
import shutil
import tempfile

from prototypes.graphhopper11 import camera_association, surface_policy
from prototypes.graphhopper11.import_provenance import bounded_process
from prototypes.graphhopper11.isolated_app import JAR_SHA256, RUNNER, digest, graph_files, version
from prototypes.graphhopper11.surface_routing import source_geometry, _line, _point, _position


def match_selected_inventory(snapshot, inventory):
    """Interpret observations, not trusted import lineage or complete coverage."""
    rows, signals = camera_association.source_relations(snapshot)
    ways = source_geometry(snapshot)
    selected = sorted({row['osm_way_id'] for row in rows if row['status'] == 'SOURCE_EXPLICIT_ENFORCEMENT_ROLES'})
    if (not isinstance(inventory, dict) or set(inventory) != {'selected_way_ids', 'scanned_edges', 'scan_complete', 'rows'}
            or inventory['selected_way_ids'] != selected or inventory['scan_complete'] is not True
            or type(inventory['scanned_edges']) is not int or not 1 <= inventory['scanned_edges'] <= 20000000
            or not isinstance(inventory['rows'], list) or len(inventory['rows']) > 512):
        raise surface_policy.SurfaceRefused('selected_inventory_contract')
    edges, seen, points = [], set(), 0
    mismatched = set()
    for edge in inventory['rows']:
        if (not isinstance(edge, dict) or set(edge) != {'edge_key', 'osm_way_id', 'geometry'}
                or type(edge['edge_key']) is not int or not 0 <= edge['edge_key'] <= 2147483646
                or edge['edge_key'] % 2 or edge['edge_key'] in seen
                or type(edge['osm_way_id']) is not int or edge['osm_way_id'] not in selected
                or not isinstance(edge['geometry'], list) or not 2 <= len(edge['geometry']) <= 4096):
            raise surface_policy.SurfaceRefused('selected_edge_contract')
        seen.add(edge['edge_key']); points += len(edge['geometry'])
        if points > 4096:
            raise surface_policy.SurfaceRefused('selected_geometry_budget')
        shape = _line([_point(p) for p in edge['geometry']])
        matches = []
        for way, vertices in ways.items():
            if len(shape) < 2 or shape[0] not in vertices or shape[-1] not in vertices:
                continue
            start, end = vertices.index(shape[0]), vertices.index(shape[-1])
            segment = vertices[start:end+1] if start < end else tuple(reversed(vertices[end:start+1]))
            if _line(segment) == shape:
                matches.append(way)
        if matches != [edge['osm_way_id']]:
            mismatched.add(edge['osm_way_id'])
        else:
            edges.append((edge['osm_way_id'], edge['edge_key'], shape))
    if len(inventory['rows']) > inventory['scanned_edges']:
        raise surface_policy.SurfaceRefused('selected_scan_count')
    observations = []
    for item in rows:
        row = {key: copy.deepcopy(value) for key, value in item.items() if not key.startswith('_')}
        row['candidate_directed_edge_keys'] = []
        if item['status'] == 'SOURCE_EXPLICIT_ENFORCEMENT_ROLES':
            way = item['osm_way_id']; line = _line(ways[way])
            start, end = _position(item['_from'], line), _position(item['_to'], line)
            lo, hi = sorted((start, end)); segments = []
            for edge_way, key, shape in edges:
                if edge_way != way:
                    continue
                first, last = _position(shape[0], line), _position(shape[-1], line)
                a, b = max(lo, min(first, last)), min(hi, max(first, last))
                if a < b:
                    segments.append((a, b, key if (last > first) == (end > start) else key ^ 1))
            cursor, keys = lo, []
            for a, b, key in sorted(segments):
                if a != cursor:
                    break
                cursor = b; keys.append(key)
            else:
                if cursor == hi and keys and way not in mismatched:
                    row.update(status='MATCHED_SELECTED_SOURCE_AND_NATIVE_DIRECTION', reason=None,
                               candidate_directed_edge_keys=keys if end > start else list(reversed(keys)))
            if not row['candidate_directed_edge_keys']:
                row.update(status='UNVERIFIED', reason='selected_geometry_or_interval_unverified')
        observations.append(row)
    snapshot.verify()
    return dict(observations=observations, signal_nodes_without_red_light_relation=signals,
                selected_way_ids=selected, scanned_edges=inventory['scanned_edges'],
                unmatched_geometry_way_ids=sorted(mismatched), inventory_sha256=version(inventory))


def run_pilot(*, jar, config, graph, source, expected, compiled_runner=None):
    """Read existing files; only ephemeral scratch is writable. No service/import."""
    if not isinstance(expected, dict) or set(expected) != {'source_sha256', 'config_sha256', 'graph_version'}:
        raise surface_policy.SurfaceRefused('pilot_expected_identities')
    java = shutil.which('java')
    if not java:
        raise surface_policy.SurfaceRefused('pilot_java_unavailable')
    paths = {name: Path(value).resolve(strict=True) for name, value in
             dict(jar=jar, config=config, graph=graph, source=source).items()}
    def identities():
        return dict(source_sha256=digest(paths['source']), config_sha256=digest(paths['config']),
                    graph_version=version(graph_files(paths['graph'])))
    if digest(paths['jar']) != JAR_SHA256 or identities() != expected:
        raise surface_policy.SurfaceRefused('pilot_identity_mismatch')
    runner_sha = digest(RUNNER)
    producer_sha = digest(__file__)
    snapshot = surface_policy.load_source(paths['source'], expected['source_sha256'])
    observations, _ = camera_association.source_relations(snapshot)
    selected = sorted({row['osm_way_id'] for row in observations if row['status'] == 'SOURCE_EXPLICIT_ENFORCEMENT_ROLES'})
    if not selected:
        raise surface_policy.SurfaceRefused('pilot_no_supported_relations')
    with tempfile.TemporaryDirectory(prefix='gh11-country-pilot-') as scratch:
        fixture = Path(scratch) / 'fixture.json'
        fixture.write_text(json.dumps(dict(cases=[], audit_selected_ways=dict(way_ids=selected))))
        command = [java, '-Xmx1024m', '-XX:ActiveProcessorCount=1', '--class-path',
                   str(paths['jar']), str(RUNNER), str(paths['config']), str(paths['graph']), str(fixture)]
        if compiled_runner is not None:
            from prototypes.graphhopper11.compiled_runner import CompiledRunner
            if type(compiled_runner) is not CompiledRunner:
                raise surface_policy.SurfaceRefused('compiled_runner_factory_required')
            command = compiled_runner.command(java, 1024, paths['jar'], paths['config'], paths['graph'], fixture)
        result = bounded_process(command, scratch, timeout=120)
        if compiled_runner is not None:
            compiled_runner.verify()
    if result['returncode'] != 0 or result['reason'] is not None:
        raise surface_policy.SurfaceRefused('pilot_native_failed_or_budget_exhausted')
    lines = [line[len('VOYAGR_GH11_REGRESSION '):] for line in result['output'].decode().splitlines()
             if line.startswith('VOYAGR_GH11_REGRESSION ')]
    if len(lines) != 1:
        raise surface_policy.SurfaceRefused('pilot_native_report')
    report = json.loads(lines[0])
    if (report.get('engine_version') != '11.1' or report.get('audit_only') is not True
            or report.get('navigation_allowed') is not False or report.get('production_migration') != 'NO_GO'):
        raise surface_policy.SurfaceRefused('pilot_native_contract')
    matched = match_selected_inventory(snapshot, report['selected_way_inventory'])
    if (identities() != expected or digest(paths['jar']) != JAR_SHA256
            or digest(RUNNER) != runner_sha or digest(__file__) != producer_sha):
        raise surface_policy.SurfaceRefused('pilot_inputs_changed')
    return dict(schema=1, status='SELECTED_COUNTRY_GRAPH_OBSERVATION', **matched,
                **expected, engine_sha256=JAR_SHA256, runner_sha256=runner_sha, producer_sha256=producer_sha,
                source_extract_parent_provenance='UNVERIFIED', import_lineage='UNVERIFIED',
                coverage='UNVERIFIED', freshness='UNVERIFIED', route_traversal='UNVERIFIED',
                route_preview_allowed=False, navigation_allowed=False,
                automatic_selection_allowed=False, production_migration='NO_GO')
