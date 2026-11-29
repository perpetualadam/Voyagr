"""Operator-only local XML import and full-request acceptance; never a service.

Inputs and artifact identities are execution evidence, not signed coverage claims.
No downloads, PBF conversion, existing graph adoption or production configuration.
"""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import re

from prototypes.graphhopper11 import surface_policy as source
from prototypes.graphhopper11.surface_routing import prepare_observed_import, source_geometry
from prototypes.graphhopper11.crossing_association import source_memberships
from prototypes.graphhopper11.isolated_app import LocalJavaBridge, Refused
from prototypes.graphhopper11.app_request_bridge import RegisteredAppRequestBridge, public_request_template, adapt_app_request

FLAGS = {'no_unpaved': 'unpaved', 'no_motorways': 'motorways', 'no_tolls': 'tolls',
         'no_ferries': 'ferries', 'no_speed_cameras': 'speed_cameras',
         'no_red_light_cameras': 'red_light_cameras', 'no_railway_crossings': 'railway_crossings',
         'no_traffic_lights': 'traffic_lights'}
REFUSALS = frozenset(('mandatory_policy_unavailable', 'engine_refused', 'journey_not_registered'))


class OperatorRefused(ValueError):
    """Safe reason codes only; no paths, credentials, coordinates or engine bodies."""


def _bound(path, expected):
    if not source._sha(expected):
        raise OperatorRefused('operator_hash_contract')
    data = source._read(path)
    if hashlib.sha256(data).hexdigest() != expected:
        raise OperatorRefused('operator_input_changed')
    return data


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise OperatorRefused('operator_json_duplicate_key')
        result[key] = value
    return result


def _json(data):
    if len(data) > 256 * 1024:
        raise OperatorRefused('operator_json_limits')
    def constant(_):
        raise OperatorRefused('operator_json_number')
    def floating(value):
        number = float(value)
        if not math.isfinite(number):
            raise OperatorRefused('operator_json_number')
        return number
    try:
        return json.loads(data, object_pairs_hook=_pairs, parse_constant=constant, parse_float=floating)
    except (ValueError, UnicodeError, RecursionError):
        raise OperatorRefused('operator_json_contract') from None


def _plan(registry, plan):
    if (not isinstance(registry, dict) or not set(registry) <= {'cases', 'associations',
            'crossing_inventory_case', 'camera_inventory_case', 'signal_inventory_case'}
            or not isinstance(registry.get('cases'), list) or not 1 <= len(registry['cases']) <= 10):
        raise OperatorRefused('operator_registry_contract')
    if 'associations' in registry and (not isinstance(registry['associations'], list) or not 1 <= len(registry['associations']) <= 10):
        raise OperatorRefused('operator_registry_contract')
    cases = {}
    for case in registry['cases']:
        if (not isinstance(case, dict) or not isinstance(case.get('id'), str)
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', case['id']) is None
                or case['id'] in cases or not (case.get('no_unpaved') is True or case.get('observe_source') is True)
                or any(key in case for key in ('observed_surface_import',))
                or any(key.startswith('_') for key in case)):
            raise OperatorRefused('operator_case_contract')
        if any(flag in case and type(case[flag]) is not bool for flag in (*FLAGS, "observe_source")):
            raise OperatorRefused('operator_case_contract')
        tolerance = case.get('max_snap_distance_m')
        if type(tolerance) not in (int, float) or not math.isfinite(tolerance) or not 0 < tolerance <= 1:
            raise OperatorRefused('operator_snap_tolerance_contract')
        public_request_template(case)
        cases[case['id']] = case
    if (not isinstance(plan, list) or not 1 <= len(plan) <= 10
            or any(not isinstance(row, dict) or set(row) not in (
                {'case_id', 'request', 'expected_routes'}, {'case_id', 'request', 'expected_refusal'})
                or not isinstance(row['case_id'], str) or row['case_id'] not in cases for row in plan)
            or len({row['case_id'] for row in plan}) != len(plan)
            or {row['case_id'] for row in plan} != set(cases)):
        raise OperatorRefused('operator_plan_contract')
    for row in plan:
        case = cases[row['case_id']]
        if 'expected_routes' in row:
            if type(row['expected_routes']) is not int or not 1 <= row['expected_routes'] <= 3:
                raise OperatorRefused('operator_plan_contract')
            adapted = adapt_app_request(row['request'], case)
            required = {category for flag, category in FLAGS.items() if case.get(flag) is True}
            selected = {r['category'] for r in adapted['policy_request']['requirements']
                        if r['enabled'] and r['mode'] == 'mandatory'}
            if not required <= selected:
                raise OperatorRefused('operator_selected_rules_missing')
        elif not isinstance(row['expected_refusal'], str) or row['expected_refusal'] not in REFUSALS:
            raise OperatorRefused('operator_refusal_contract')
    return cases


def _write(path, value):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def prepare_operator_preview(*, jar, source_path, source_sha256, registry_path,
                             registry_sha256, plan_path, plan_sha256, output):
    """Create only a new private workspace. Never overwrite, start or publish.

    All registered cases must have explicit expected outcomes and full requests.
    Success retains raw manifests privately; the report omits route locations.
    A refusal is not a proof of route impossibility, completeness or freshness.
    """
    output = Path(output)
    created = False
    try:
        if output.is_symlink() or output.name in ('', '.', '..'):
            raise OperatorRefused('operator_output_contract')
        output = output.parent.resolve(strict=True) / output.name
        if re.fullmatch(r'/[A-Za-z0-9_./-]+', str(output)) is None:
            raise OperatorRefused('operator_output_contract')
        code = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        inputs = ((source_path, source_sha256), (registry_path, registry_sha256), (plan_path, plan_sha256))
        raw, registry_data, plan_data = (_bound(path, sha) for path, sha in inputs)
        registry, plan = _json(registry_data), _json(plan_data)
        _plan(registry, plan)
        snapshot = source.load_source(source_path, source_sha256)
        source_geometry(snapshot)
        source_memberships(snapshot)
        output.mkdir(mode=0o700)  # Existing paths and symlinks refuse; no overwrite or cleanup.
        created = True
        manifest = prepare_observed_import(jar, output, raw, copy.deepcopy(registry))
        bridge = LocalJavaBridge(manifest)
        adapter = RegisteredAppRequestBridge(bridge)
        identities = {key: manifest[key] for key in ('graph_version', 'source_version', 'policy_version')}
        outcomes = []
        for row in plan:
            bridge.verify(check_source=True)
            try:
                result = adapter.calculate(row['case_id'], row['request'], identities, bypass_cache=True)
            except Refused as error:
                if row.get('expected_refusal') != str(error):
                    raise OperatorRefused('operator_unexpected_refusal') from None
                outcomes.append({'case_id': row['case_id'], 'outcome': 'EXPECTED_REFUSAL',
                                 'reason': str(error), 'route_absence_proven': False})
            else:
                if 'expected_refusal' in row:
                    raise OperatorRefused('operator_expected_refusal_missing')
                if len(result['candidates']) != row['expected_routes']:
                    raise OperatorRefused('operator_route_count_mismatch')
                restored = adapter.restore(result['plan_reference'])
                if restored['plan_reference'] != result['plan_reference']:
                    raise OperatorRefused('operator_restore_binding_mismatch')
                for checked in (result, restored):
                    if (checked['navigation_allowed'] is not False or
                            checked['policy_report']['unresolved_mandatory'] or
                            checked['app_preview']['navigation_allowed'] is not False or
                            len(checked['candidates']) != row['expected_routes']):
                        raise OperatorRefused('operator_preview_contract')
                outcomes.append({'case_id': row['case_id'], 'outcome': 'VALIDATED_PREVIEW',
                    'candidate_count': len(result['candidates']), 'restore_validated': True,
                    'policy_fingerprint': result['policy_report']['fingerprint'],
                    'request_binding': result['request_binding']})
            bridge.verify(check_source=True)
        for path, sha in inputs:
            _bound(path, sha)
        if hashlib.sha256(Path(__file__).read_bytes()).hexdigest() != code:
            raise OperatorRefused('operator_code_changed')
        report = {'schema': 1, 'status': 'PASS_LOCAL_SOURCE_ACCEPTANCE', **identities,
            'input_source_sha256': source_sha256, 'input_registry_sha256': registry_sha256,
            'input_plan_sha256': plan_sha256, 'operator_tool_sha256': code,
            'scope': 'bounded_operator_xml_and_registered_requests', 'outcomes': outcomes,
            'navigation_allowed': False, 'automatic_selection_allowed': False,
            'source_authenticity': 'UNVERIFIED', 'hazard_coverage': 'UNVERIFIED',
            'freshness': 'UNVERIFIED', 'real_world_behavior': 'UNVERIFIED',
            'production_migration': 'NO_GO'}
        _write(output / 'manifest.json', manifest)
        _write(output / 'acceptance-report.json', report)
        _write(output / 'ready.json', {'schema': 1, 'status': 'PREVIEW_PREPARED',
            'manifest_sha256': hashlib.sha256(source._read(output / 'manifest.json')).hexdigest(),
            'report_sha256': hashlib.sha256(source._read(output / 'acceptance-report.json')).hexdigest(),
            'navigation_allowed': False})
        return report
    except Exception as error:
        reason = str(error) if isinstance(error, OperatorRefused) else 'operator_acceptance_failed'
        if created:
            try:
                _write(output / 'failure-report.json', {'status': 'REFUSED', 'reason': reason,
                    'navigation_allowed': False, 'production_migration': 'NO_GO'})
            except OSError:
                pass
        raise OperatorRefused(reason) from None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('jar', 'source-path', 'registry-path', 'plan-path', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    for name in ('source-sha256', 'registry-sha256', 'plan-sha256'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args(argv)
    try:
        report = prepare_operator_preview(**vars(args))
    except OperatorRefused as error:
        print(json.dumps({'status': 'REFUSED', 'reason': str(error), 'navigation_allowed': False}))
        return 1
    print(json.dumps({key: report[key] for key in ('status', 'graph_version', 'source_version', 'policy_version',
                                                'navigation_allowed', 'production_migration')}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
