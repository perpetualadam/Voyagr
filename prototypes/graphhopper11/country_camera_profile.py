"""One-shot, in-process profiling of a registered country preview; no listener/cache."""
import argparse
import base64
from contextlib import contextmanager, ExitStack
import json
import math
import os
from pathlib import Path
import secrets
import statistics
import time

from prototypes.graphhopper11.country_camera_bridge import RegisteredCountryCameraBridge
from prototypes.graphhopper11.isolated_app import build_manifest, create_app, digest, version, Refused


class Timings:
    """Nested wall timings: exclusive time excludes instrumented child spans."""
    def __init__(self, clock=time.perf_counter):
        self.clock = clock
        self.phase = 'setup'
        self.rows = {}
        self.stack = []
        self.native_reports = []
        self.scan_reports = []

    @contextmanager
    def measure(self, label):
        key = (self.phase, label)
        frame = [self.clock(), 0.0]
        self.stack.append(frame)
        failed = False
        try:
            yield
        except BaseException:
            failed = True
            raise
        finally:
            elapsed = self.clock() - frame[0]
            self.stack.pop()
            if self.stack:
                self.stack[-1][1] += elapsed
            row = self.rows.setdefault(key, dict(calls=0, failures=0, inclusive_s=0.0, exclusive_s=0.0))
            row['calls'] += 1
            row['failures'] += int(failed)
            row['inclusive_s'] += elapsed
            row['exclusive_s'] += max(0.0, elapsed - frame[1])

    @contextmanager
    def wrap(self, owner, name, label, *, native_report=False, scan_report=False):
        original = getattr(owner, name)
        had_instance_value = name in vars(owner)
        instance_value = vars(owner).get(name)

        def measured(*args, **kwargs):
            wall_started = self.clock() if native_report or scan_report else None
            with self.measure(label):
                result = original(*args, **kwargs)
            if native_report:
                self.native_reports.append(self.native_metrics(result, self.clock() - wall_started))
            elif scan_report:
                # Read a separate diagnostic view; never alter transport output or
                # replace the pilot's own parser/validators or return value.
                try:
                    lines = [line[len(b'VOYAGR_GH11_REGRESSION '):] for line in result['output'].splitlines()
                             if line.startswith(b'VOYAGR_GH11_REGRESSION ')]
                    if len(lines) == 1:
                        self.scan_reports.append(self.native_metrics(json.loads(lines[0]), self.clock() - wall_started))
                except (KeyError, TypeError, ValueError, UnicodeError, AttributeError):
                    pass  # Missing diagnostics grant no routing authority.
            return result

        setattr(owner, name, measured)
        try:
            yield
        finally:
            if had_instance_value:
                setattr(owner, name, instance_value)
            else:
                delattr(owner, name)

    def native_metrics(self, result, wall_s):
        def metric(value):
            return value if type(value) in (int, float) and math.isfinite(value) and value >= 0 else None
        row = dict(phase=self.phase, graph_load_ms=metric(result.get('graph_load_ms')),
                   case_query_ms=[metric(case.get('query_ms')) for case in result.get('cases', [])])
        if 'associations' in result:
            row['association_query_ms'] = [metric(case.get('query_ms')) for case in result['associations']]
        phases = result.get('native_phase_timings_ms')
        if isinstance(phases, dict):
            allowed = ('config_fixture_ms', 'hopper_init_ms', 'graph_load_ms', 'anchor_setup_ms',
                       'associations_ms', 'route_cases_ms', 'selected_inventory_ms', 'main_to_report_ms')
            row['native_phase_timings_ms'] = {key: metric(phases[key]) for key in allowed if key in phases}
            row['transport_wrapper_wall_s'] = round(wall_s, 6)
            inside = metric(phases.get('main_to_report_ms'))
            row['outside_main_to_report_s'] = round(wall_s - inside / 1000, 6) if inside is not None else None
        return row

    def report(self):
        return [dict(phase=phase, operation=operation, **{
            key: round(value, 6) if key.endswith('_s') else value for key, value in row.items()})
            for (phase, operation), row in sorted(self.rows.items())]


def profile_app(app, *, password, case_id):
    """Profile one real policy+route request after factory construction, not a benchmark."""
    bridge = app.extensions['gh11_bridge']
    if not isinstance(bridge, RegisteredCountryCameraBridge) or case_id not in bridge.cases:
        raise Refused('registered_country_profile_required')
    recorder = Timings()
    client = app.test_client()
    auth = {'Authorization': 'Basic ' + base64.b64encode(('prototype:' + password).encode()).decode()}
    phases = {}

    def call(phase, method, path, body=None):
        recorder.phase = phase
        with recorder.measure('phase_total'):
            response = client.open(path, method=method, json=body, headers=auth)
            result = response.get_json()
            if response.status_code != 200 or not isinstance(result, dict):
                raise Refused('profile_request_refused')
        phases[phase] = next(row['inclusive_s'] for row in recorder.report()
                             if row['phase'] == phase and row['operation'] == 'phase_total')
        return result

    with ExitStack() as contexts:
        for owner, name, label, native in (
            (bridge, 'verify', 'country_verify', False),
            (bridge, 'policy', 'country_policy', False),
            (bridge, 'binding', 'country_binding', False),
            (bridge, '_scan', 'selected_way_scan', False),
            (bridge._native, 'verify', 'native_identity_revalidation', False),
            (bridge._native, '_verify_full', 'full_identity_revalidation', False),
            (bridge._native, '_request_metadata', 'request_metadata_check', False),
            (bridge._native, 'validate', 'independent_result_validation', False),
            (bridge._native, '_execute', 'java_route_batch', True),
        ):
            contexts.enter_context(recorder.wrap(owner, name, label, native_report=native))
        # These module aliases are used only by the pilot. Restore all wrappers
        # before returning; this profiler runs in a separate one-shot process.
        from prototypes.graphhopper11 import country_camera_pilot as pilot
        for name, label in (('graph_files', 'scan_graph_hashes'), ('digest', 'scan_artifact_hashes'),
                            ('match_selected_inventory', 'scan_source_matching')):
            contexts.enter_context(recorder.wrap(pilot, name, label))
        contexts.enter_context(recorder.wrap(pilot, 'bounded_process', 'scan_native_process', scan_report=True))
        cases = call('case_inventory', 'GET', '/api/prototype/cases')
        versions = call('versions', 'GET', '/api/prototype/versions')
        body = dict(case_id=case_id, app_request=cases['case_requests'][case_id], **{
            key: versions[key] for key in ('graph_version', 'source_version', 'policy_version')})
        call('policy', 'POST', '/api/prototype/app-policy', body)
        result = call('route', 'POST', '/api/prototype/app-route', body)
        if (result.get('success') is not True or result.get('navigation_allowed') is not False or
                not result.get('candidates') or
                any(row.get('forbidden_traversals') != 0 for row in result['candidates'])):
            raise Refused('profile_preview_contract')
        recorder.phase = 'final_revalidation'
        with recorder.measure('phase_total'):
            bridge.verify(check_source=True)

    rows = recorder.report()
    counts = {name: sum(row['calls'] for row in rows if row['operation'] == name)
              for name in ('java_route_batch', 'selected_way_scan', 'independent_result_validation')}
    batches = 1 if bridge._batch_routes else 2
    if counts != dict(java_route_batch=batches, selected_way_scan=1, independent_result_validation=2):
        raise Refused('profile_fresh_execution_counts')
    identity_counts = {name: sum(row['calls'] for row in rows if row['operation'] == name
                       and row['phase'] in ('policy', 'route'))
                       for name in ('full_identity_revalidation', 'request_metadata_check')}
    scoped = bridge._native._identity_scope is not None
    if scoped and (identity_counts['full_identity_revalidation'] != 4 or
                   identity_counts['request_metadata_check'] == 0 or bridge._native._identity_scope.get() is not None):
        raise Refused('request_identity_boundary_counts')
    return dict(status='PASS_SELECTED_COUNTRY_PROFILE', phases_s=phases,
                identity_verification_counts=identity_counts, request_identity_scope=scoped, batch_routes=bridge._batch_routes,
                policy_and_route_s=round(phases['policy'] + phases['route'], 6),
                timings=rows, counts=counts, native_reported_timings=recorder.native_reports,
                scan_native_reported_timings=recorder.scan_reports,
                native_phase_timings_available=(len(recorder.native_reports) == batches and len(recorder.scan_reports) == 1
                    and all(all(row.get('native_phase_timings_ms', {}).get(key) is not None for key in required)
                            for rows, required in (
                                (recorder.native_reports, ('config_fixture_ms', 'hopper_init_ms', 'graph_load_ms',
                                    'anchor_setup_ms', 'associations_ms', 'route_cases_ms', 'main_to_report_ms')),
                                (recorder.scan_reports, ('config_fixture_ms', 'hopper_init_ms', 'graph_load_ms',
                                    'selected_inventory_ms', 'main_to_report_ms'))) for row in rows)),
                case_id=case_id, request_sha256=version(body['app_request']),
                candidate_count=len(result['candidates']),
                comparable_route_sha256=version([{key: row.get(key) for key in (
                    'directed_edge_keys', 'geometry', 'waypoint_indices', 'instruction_details',
                    'distance_km', 'duration_minutes')} for row in result['candidates']]),
                distances_km=[row['distance_km'] for row in result['candidates']],
                forbidden_traversals=0, graph_version=versions['graph_version'],
                source_version=versions['source_version'], policy_version=versions['policy_version'],
                config_sha256=bridge._native.manifest['hashes']['config'],
                registry_sha256=bridge._native.manifest['hashes']['registry'],
                scope='one_fresh_in_process_request_no_listener_no_cache',
                nested_inclusive_times_are_not_additive=True,
                startup_excluded_from_request_counts=True, inputs_revalidated=True,
                representative_latency_or_capacity_proven=False, coverage='UNVERIFIED',
                freshness='UNVERIFIED', import_lineage='UNVERIFIED', navigation_allowed=False,
                automatic_selection_allowed=False, production_migration='NO_GO')


def compare_profiles(source, compiled, compilation_s, preparation_s=None, *, batch_comparison=False):
    """Matching traces/geometry/instructions/metrics, never a guaranteed speedup."""
    required_counts = dict(java_route_batch=2, selected_way_scan=1, independent_result_validation=2)
    batch_counts = dict(required_counts, java_route_batch=1)
    if (any(report.get('counts') != (batch_counts if batch_comparison and index == 1 else required_counts) or report.get('status') != 'PASS_SELECTED_COUNTRY_PROFILE' or
            report.get('navigation_allowed') is not False or report.get('production_migration') != 'NO_GO'
            for index, report in enumerate((source, compiled))) or
            source['comparable_route_sha256'] != compiled['comparable_route_sha256'] or
            source['graph_version'] != compiled['graph_version'] or
            source['source_version'] != compiled['source_version'] or
            any(source[key] != compiled[key] for key in ('case_id', 'request_sha256', 'config_sha256', 'registry_sha256')) or
            (not batch_comparison and source['counts'] != compiled['counts']) or
            (batch_comparison and (source.get('batch_routes') is not False or compiled.get('batch_routes') is not True
                or source.get('request_identity_scope') is not True or compiled.get('request_identity_scope') is not True)) or
            source['forbidden_traversals'] != 0 or compiled['forbidden_traversals'] != 0):
        raise Refused('compiled_profile_equivalence_refused')
    return dict(status='PASS_SOURCE_COMPILED_COMPARISON', source_launch=source,
                compiled_launch=compiled, compilation_s=round(compilation_s, 6),
                compiled_preparation_s=round(preparation_s, 6) if preparation_s is not None else None,
                equivalent_selected_routes=True,
                observed_request_delta_s=round(source['policy_and_route_s'] - compiled['policy_and_route_s'], 6),
                run_order=['source', 'compiled'], repetitions_per_mode=1,
                order_cache_and_host_load_bias_not_controlled=True,
                representative_latency_or_capacity_proven=False,
                navigation_allowed=False, automatic_selection_allowed=False, production_migration='NO_GO')


def repeat_route_batch(run, runner, repetitions):
    """Bounded alternating pairs, fresh factories/queries, fail on any drift."""
    if type(repetitions) is not int or repetitions not in (2, 4, 6):
        raise Refused('route_batch_repetition_limit')
    samples = []
    reference = None
    for index in range(repetitions):
        order = ['separate_routes', 'batched_routes']
        if index % 2:
            order.reverse()
        profiles = {}
        for mode in order:
            profiles[mode] = run(runner, request_identity_scope=True, batch_routes=mode == 'batched_routes')
        separate, batched = profiles['separate_routes'], profiles['batched_routes']
        for profile in (separate, batched):
            value = profile.get('policy_and_route_s')
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise Refused('route_batch_sample_timing')
        paired = compare_profiles(separate, batched, runner.compilation_s,
                                  runner.preparation_s, batch_comparison=True)
        if reference is not None:
            compare_profiles(reference, separate, runner.compilation_s)
        else:
            reference = separate
        samples.append(dict(pair=index + 1, run_order=order, **profiles,
                            observed_request_delta_s=paired['observed_request_delta_s']))
    def distribution(values):
        return dict(min_s=round(min(values), 6), median_s=round(statistics.median(values), 6),
                    max_s=round(max(values), 6))
    deltas = [row['observed_request_delta_s'] for row in samples]
    return dict(status='PASS_ALTERNATING_ROUTE_BATCH_COMPARISON', samples=samples,
                repetitions_per_mode=repetitions, alternating_first_mode=True,
                compilation_s=round(runner.compilation_s, 6),
                compiled_preparation_s=round(runner.preparation_s, 6),
                policy_and_route_distribution={mode: distribution([row[mode]['policy_and_route_s'] for row in samples])
                    for mode in ('separate_routes', 'batched_routes')},
                paired_delta_distribution=distribution(deltas),
                batched_faster_pair_count=sum(value > 0 for value in deltas),
                equivalent_selected_routes=True,
                order_cache_and_host_load_bias_not_controlled=True,
                representative_latency_or_capacity_proven=False,
                navigation_allowed=False, automatic_selection_allowed=False, production_migration='NO_GO')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('jar', 'graph', 'config', 'source', 'registry'):
        parser.add_argument('--' + name, required=True, type=Path)
    for name in ('source-sha256', 'config-sha256', 'graph-version', 'case-id'):
        parser.add_argument('--' + name, required=True)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--compare-compiled-runner', action='store_true',
                        help='Compare fresh source and compiled launches; diagnostic only')
    modes.add_argument('--compare-request-identity', action='store_true',
                        help='Compare compiled strict hashing with request-scoped hashing; diagnostic only')
    modes.add_argument('--compare-route-batch', action='store_true',
                        help='Compare request-scoped separate versus paired fresh route queries')
    parser.add_argument('--route-batch-repetitions', type=int, choices=(2, 4, 6),
                        help='Alternate first mode across this many fresh pairs; requires --compare-route-batch')
    args = parser.parse_args()
    if args.route_batch_repetitions is not None and not args.compare_route_batch:
        parser.error('--route-batch-repetitions requires --compare-route-batch')
    stage = 'manifest'
    try:
        if args.compare_request_identity or args.compare_route_batch:
            stage = 'readonly_inputs'
            from prototypes.graphhopper11.request_identity import metadata
            from prototypes.graphhopper11.isolated_app import RUNNER, COMPILER, SETTINGS_SOURCES, BROWSER_ASSETS, VIEWER_FILES
            files = [getattr(args, name) for name in ('jar', 'config', 'source', 'registry')]
            files += [RUNNER, COMPILER, Path(__file__), Path(__file__).with_name('request_identity.py'),
                      Path(__file__).with_name('isolated_app.py'), Path(__file__).with_name('country_camera_bridge.py'),
                      Path(__file__).with_name('country_camera_pilot.py'), Path(__file__).with_name('compiled_runner.py')]
            files += list(SETTINGS_SOURCES.values()) + list(BROWSER_ASSETS.values()) + list(VIEWER_FILES.values())
            watched = metadata(files, [args.graph])
            if any(not (os.statvfs(path).f_flag & os.ST_RDONLY) for path in watched):
                raise Refused('request_identity_readonly_inputs_required')
        expected = dict(source_sha256=args.source_sha256, config_sha256=args.config_sha256,
                        graph_version=args.graph_version)
        def run(compiled_runner=None, request_identity_scope=False, batch_routes=False):
            password = secrets.token_hex(32)
            before = time.perf_counter()
            manifest = build_manifest(**{name: getattr(args, name) for name in ('jar', 'graph', 'config', 'source', 'registry')})
            app = create_app(manifest, password=password, country_expected=expected,
                             isolated_country=True, country_compiled_runner=compiled_runner,
                             country_request_identity_scope=request_identity_scope, country_batch_routes=batch_routes)
            startup_s = time.perf_counter() - before
            result = profile_app(app, password=password, case_id=args.case_id)
            result.update(manifest_and_factory_startup_s=round(startup_s, 6),
                          launch_mode='compiled_route_batch' if batch_routes else 'compiled_request_identity' if request_identity_scope else 'compiled' if compiled_runner else 'source',
                          profiler_sha256=digest(__file__), config_sha256=manifest['hashes']['config'],
                          registry_sha256=manifest['hashes']['registry'])
            return result
        if args.compare_request_identity or args.compare_route_batch:
            from prototypes.graphhopper11.compiled_runner import CompiledRunner
            stage = 'compilation'
            with CompiledRunner(args.jar) as runner:
                if args.route_batch_repetitions is not None:
                    stage = 'alternating_route_batch_profiles'
                    report = repeat_route_batch(run, runner, args.route_batch_repetitions)
                    report['read_only_input_mounts_verified'] = True
                else:
                    stage = 'compiled_strict_profile'
                    strict = run(runner, request_identity_scope=args.compare_route_batch)
                    stage = 'request_identity_profile'
                    scoped = run(runner, request_identity_scope=True, batch_routes=args.compare_route_batch)
                    stage = 'comparison'
                    report = compare_profiles(strict, scoped, runner.compilation_s, runner.preparation_s, batch_comparison=args.compare_route_batch)
                    report['status'] = 'PASS_REQUEST_IDENTITY_COMPARISON'
                    report['read_only_input_mounts_verified'] = True
                    report['compiled_strict'] = report.pop('source_launch')
                    report['compiled_request_identity'] = report.pop('compiled_launch')
                    report['run_order'] = ['compiled_strict', 'compiled_request_identity']
                    if args.compare_route_batch:
                        report['status'] = 'PASS_ROUTE_BATCH_COMPARISON'
                        report['separate_routes'] = report.pop('compiled_strict')
                        report['batched_routes'] = report.pop('compiled_request_identity')
                        report['run_order'] = ['separate_routes', 'batched_routes']
        else:
            stage = 'source_profile'
            report = run()
            if args.compare_compiled_runner:
                from prototypes.graphhopper11.compiled_runner import CompiledRunner
                stage = 'compilation'
                with CompiledRunner(args.jar) as runner:
                    stage = 'compiled_profile'
                    compiled = run(runner)
                    compiled['compiled_runner_identity'] = runner.identity
                    stage = 'comparison'
                    report = compare_profiles(report, compiled, runner.compilation_s, runner.preparation_s)
    except Exception as error:
        print(json.dumps(dict(status='REFUSED', stage=stage, error_type=type(error).__name__,
                              reason='country_profile_failed', navigation_allowed=False,
                              production_migration='NO_GO')))
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
