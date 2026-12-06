"""Operator-installed registered country-graph previews; never general coverage."""
import copy
import json
import math
from pathlib import Path
import re
import tempfile
import threading

from prototypes.graphhopper11 import camera_association, country_camera_pilot
from prototypes.graphhopper11.app_request_bridge import RegisteredAppRequestBridge
from prototypes.graphhopper11.isolated_app import (
    LocalJavaBridge, Refused, PolicyRefused, app_preview, digest, version,
)
from prototypes.graphhopper11.policy_compiler import compile_policy


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Refused('country_registry_duplicate_key')
        result[key] = value
    return result


class RegisteredCountryCameraBridge:
    """Small, fixed public journeys on a retained graph; always fresh, no cache.

    The local bridge is reused for transport and independent result validation,
    not its small-source import mechanism. Camera association is separately tied
    to a fresh selected-way scan. All successful results remain non-navigable.
    """
    def __init__(self, manifest, *, expected, isolated=False, java='java', compiled_runner=None, request_identity_scope=False, batch_routes=False):
        if isolated is not True:
            raise Refused('country_isolated_factory_required')
        if type(batch_routes) is not bool or (batch_routes and (compiled_runner is None or request_identity_scope is not True)):
            raise Refused('country_batch_requires_compiled_request_scope')
        self._batch_routes = batch_routes
        expected_fields = {'source_sha256', 'config_sha256', 'graph_version'}
        if (not isinstance(expected, dict) or set(expected) != expected_fields or
                any(not isinstance(v, str) or re.fullmatch(r'[0-9a-f]{64}', v) is None
                    for v in expected.values())):
            raise Refused('country_expected_identities')
        if (not isinstance(manifest, dict) or manifest.get('source_version') != expected['source_sha256'] or
                manifest.get('graph_version') != expected['graph_version'] or
                manifest.get('hashes', {}).get('config') != expected['config_sha256']):
            raise Refused('country_identity_mismatch')
        self.expected = copy.deepcopy(expected)
        path = Path(manifest['paths']['registry'])
        if path.is_symlink() or not path.is_file():
            raise Refused('country_registry_file_contract')
        with path.open('rb') as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise Refused('country_registry_file_limit')
        registry = json.loads(raw, object_pairs_hook=_unique_object)
        if (not isinstance(registry, dict) or set(registry) != {'cases', 'associations', 'country_camera_relations'} or
                not isinstance(registry['cases'], list) or not 1 <= len(registry['cases']) <= 4 or
                not isinstance(registry['associations'], list) or not 1 <= len(registry['associations']) <= 4 or
                not isinstance(registry['country_camera_relations'], dict)):
            raise Refused('country_registry_contract')
        relation_map = registry['country_camera_relations']
        if (not relation_map or len(relation_map) != len(registry['associations']) or
                any(not isinstance(k, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', k)
                    or type(v) is not int or v <= 0 for k, v in relation_map.items()) or
                len(set(relation_map.values())) != len(relation_map)):
            raise Refused('country_relation_registry')
        def valid_points(points, count=None):
            return (isinstance(points, list) and (len(points) == count if count else 2 <= len(points) <= 5)
                    and all(isinstance(point, list) and len(point) == 2
                            and all(type(v) in (int, float) and math.isfinite(v) for v in point)
                            and -90 <= point[0] <= 90 and -180 <= point[1] <= 180 for point in points))
        seen = set()
        for association in registry['associations']:
            if (not isinstance(association, dict) or set(association) != {
                    'id', 'points', 'expected_osm_way_ids', 'max_snap_distance_m'} or
                    not isinstance(association['id'], str) or
                    association['id'] not in relation_map or association['id'] in seen or
                    not valid_points(association['points']) or
                    not isinstance(association['expected_osm_way_ids'], list) or
                    len(association['expected_osm_way_ids']) != 1 or
                    type(association['expected_osm_way_ids'][0]) is not int or
                    not 0 < association['expected_osm_way_ids'][0] <= 2147483647 or
                    association['max_snap_distance_m'] != 1 or type(association['max_snap_distance_m']) is not int):
                raise Refused('country_association_registry')
            seen.add(association['id'])
        for case in registry['cases']:
            if (not isinstance(case, dict) or set(case) != {
                    'id', 'points', 'alternatives', 'max_snap_distance_m', 'blocked_associations'} or
                    not valid_points(case['points'], 2) or case['points'][0] == case['points'][1] or
                    type(case['alternatives']) is not bool or type(case['max_snap_distance_m']) is not int or
                    case['max_snap_distance_m'] != 1 or not isinstance(case['blocked_associations'], list) or
                    any(not isinstance(name, str) for name in case['blocked_associations']) or
                    sorted(case['blocked_associations']) != sorted(relation_map)):
                raise Refused('country_case_registry')
        self._native = LocalJavaBridge(manifest, java=java, timeout=120, heap_mb=1024, compiled_runner=compiled_runner,
                                       request_identity_scope=request_identity_scope)
        self._relations = copy.deepcopy(relation_map)
        self._registry = copy.deepcopy(registry)
        self.cases = copy.deepcopy(self._native.cases)
        self._case_identity = version(self.cases)
        self._runtime = {str(p): digest(p) for p in (
            Path(__file__), Path(country_camera_pilot.__file__), Path(camera_association.__file__))}
        self.manifest = copy.deepcopy(manifest)
        self.manifest['policy_version'] = version([
            manifest['policy_version'], self._runtime, self.expected, self._relations])
        if compiled_runner is not None:
            self.manifest['policy_version'] = version([self.manifest['policy_version'], compiled_runner.identity])
        if request_identity_scope:
            from prototypes.graphhopper11 import request_identity
            self._runtime[str(Path(request_identity.__file__))] = digest(request_identity.__file__)
            self.manifest['policy_version'] = version([self.manifest['policy_version'],
                'request_scoped_identity', digest(request_identity.__file__)])
        if batch_routes:
            self.manifest['policy_version'] = version([self.manifest['policy_version'], 'fresh_route_pair_batch'])
        self._batch_identity = batch_routes
        self._manifest_identity = version(self.manifest)
        self._expected_identity = version(self.expected)
        self._lock = threading.Lock()
        self._proof = self._scan()
        self._proof_identity = version(self._proof)
        self.verify()

    def _scan(self):
        paths = self._native.manifest['paths']
        options = {}
        if self._native._compiled_runner is not None:
            options['compiled_runner'] = self._native._compiled_runner
        report = country_camera_pilot.run_pilot(
            jar=paths['jar'], config=paths['config'], graph=paths['graph'],
            source=paths['source'], expected=self.expected, **options)
        by_id = {row.get('osm_relation_id'): row for row in report['observations']
                 if row.get('osm_relation_id') is not None}
        for association in self._registry['associations']:
            row = by_id.get(self._relations[association['id']])
            if (not row or row['category'] != 'speed_cameras' or
                    row['status'] != 'MATCHED_SELECTED_SOURCE_AND_NATIVE_DIRECTION' or
                    not row['candidate_directed_edge_keys'] or
                    association['expected_osm_way_ids'] != [row['osm_way_id']]):
                raise Refused('country_selected_camera_unverified')
        return report

    def request_scope(self):
        return self._native.request_scope(extra_files=tuple(self._runtime),
            extra_memory=self._context_identity, extra_verify=self._verify_context)

    def _context_identity(self):
        return version([self._batch_routes, self.manifest, self.expected, self.cases, self._registry,
                        self._relations, self._proof, self._runtime,
                        self._native.registry, self._native.cases])

    def verify(self, *, check_source=False):
        self._native.verify(check_source=True)
        self._verify_context()

    def _verify_context(self):
        if (self._batch_routes is not self._batch_identity or version(self.manifest) != self._manifest_identity or
                version(self.expected) != self._expected_identity or
                version(self.cases) != self._case_identity or
                self._native.registry != self._registry or
                self._native.cases != self.cases or
                self._native.registry.get('country_camera_relations') != self._relations or
                version(self._proof) != self._proof_identity or
                {name: digest(name) for name in self._runtime} != self._runtime):
            raise Refused('country_context_changed')

    def settings(self, case_id):
        return dict(self._native.settings(case_id), no_speed_cameras=True,
                    camera_scope='operator_selected_relations_only')

    def policy(self, case_id, selected=None):
        self.verify()
        if case_id not in self.cases:
            raise Refused('case_not_registered')
        policy = compile_policy(selected if selected is not None else {
            'profile': 'car', 'requirements': []}, registered_no_speed_cameras=True)
        speed = next((r for r in policy['rules'] if r['category'] == 'speed_cameras'), None)
        if not speed or speed['enabled'] is not True or speed['mode'] != 'mandatory':
            raise Refused('country_selected_camera_rule_required')
        policy.update(scope='registered_country_selected_relations_only',
                      camera_coverage='UNVERIFIED', camera_freshness='UNVERIFIED')
        for row in policy['rules']:
            if row['category'] == 'speed_cameras' and row['state'] == 'COMPILED':
                row.update(reason='registered_selected_country_keys_and_trace_validation',
                           message='Selected relation preview only; general camera compliance is unverified.')
        return policy

    def binding(self, case_id, selected=None):
        return version([self.manifest['policy_version'], self._native.binding(case_id),
                        self.policy(case_id, selected)['selected']])

    def _execute_case(self, case):
        fixture = copy.deepcopy(self._registry)
        fixture['cases'] = [dict(case, include_path_data=True)]
        with tempfile.TemporaryDirectory(prefix='gh11-country-app-') as directory:
            path = Path(directory) / 'request.json'
            path.write_text(json.dumps(fixture))
            return self._native._execute(path, directory)

    def _execute_pair(self, baseline, excluded):
        """One fresh process/graph, two ordered fresh queries; no cross-request reuse."""
        fixture = copy.deepcopy(self._registry)
        fixture['cases'] = [dict(case, include_path_data=True) for case in (baseline, excluded)]
        with tempfile.TemporaryDirectory(prefix='gh11-country-pair-') as directory:
            path = Path(directory) / 'request.json'
            path.write_text(json.dumps(fixture))
            report = self._native._execute(path, directory)
        rows = report.get('cases')
        if not isinstance(rows, list) or len(rows) != 2:
            raise Refused('country_batch_case_contract')
        # Preserve every envelope/association field for both unchanged validators.
        return tuple(dict(report, cases=[row]) for row in rows)

    def _check_associations(self, report, proof):
        expected = {name: next(row['candidate_directed_edge_keys'] for row in proof['observations']
                              if row.get('osm_relation_id') == relation)
                    for name, relation in self._relations.items()}
        evidence = report.get('associations')
        if not isinstance(evidence, list) or len(evidence) != len(expected):
            raise Refused('country_association_evidence')
        seen = set()
        for row in evidence:
            name = row.get('id')
            candidates = row.get('candidates', [])
            if (name not in expected or name in seen or len(candidates) != 1 or
                    candidates[0].get('directed_edge_keys') != expected[name]):
                raise Refused('country_association_evidence')
            seen.add(name)
        return sorted({key for keys in expected.values() for key in keys})

    def route(self, case_id, selected=None, *, force_refresh=False, evidence_cache=None, cache_key=None):
        policy = self.policy(case_id, selected)
        if not policy['route_preview_allowed']:
            raise PolicyRefused(policy)
        if evidence_cache is not None or cache_key is not None:
            raise Refused('country_cache_not_enabled')
        if not self._lock.acquire(blocking=False):
            raise Refused('transport_busy')
        try:
            self.verify()
            proof = self._scan()
            if version(proof) != self._proof_identity:
                raise Refused('country_association_changed')
            case = copy.deepcopy(self.cases[case_id])
            baseline_case = dict(case, alternatives=False)
            baseline_case.pop('blocked_associations')
            if self._batch_routes:
                baseline_report, report = self._execute_pair(baseline_case, case)
            else:
                baseline_report = self._execute_case(baseline_case)
            blocked = self._check_associations(baseline_report, proof)
            baseline = self._native.validate(baseline_report, baseline_case)
            if not any(set(c['directed_edge_keys']).intersection(blocked) for c in baseline['candidates']):
                raise Refused('country_baseline_does_not_exercise_exclusion')
            if not self._batch_routes:
                report = self._execute_case(case)
            if self._check_associations(report, proof) != blocked:
                raise Refused('country_association_changed')
            # Reuse the full independent geometry/instruction/QueryGraph validator.
            # Empty policy is structural validation only: selected policy was checked
            # above, controls the fixed exclusions, and is restored below unchanged.
            result = self._native.validate(report, case)
            # Only the outer full-request adapter may issue a saved reference.
            result.pop('plan_reference', None)
            self.verify()
            result.update(**{key: self.manifest[key] for key in (
                'graph_version', 'source_version', 'policy_version')},
                policy_report=policy, selected_settings=self.settings(case_id),
                request_binding=self.binding(case_id, selected),
                baseline_exercises_exclusion=True,
                country_camera_evidence=copy.deepcopy(proof),
                cache_policy='bypass_country_registered_preview')
            for candidate in result['candidates']:
                candidate['source_camera_evidence'] = dict(
                    status='SELECTED_COUNTRY_RELATION_KEYS_EXCLUDED',
                    selected_relation_ids=sorted(self._relations.values()),
                    graph_version=self.manifest['graph_version'],
                    inventory_sha256=proof['inventory_sha256'],
                    coverage='UNVERIFIED', freshness='UNVERIFIED', import_lineage='UNVERIFIED')
            result['app_preview'] = app_preview(result)
            return result
        finally:
            self._lock.release()

    def app_bridge(self):
        """Explicit local factory only; installs no Flask extension or listener."""
        return RegisteredAppRequestBridge(self)
