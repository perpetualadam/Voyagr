"""Profiling preserves real calls, nested accounting and country validation gates."""
import copy
import json
import math
import subprocess
import sys
from unittest.mock import Mock

import pytest

from prototypes.graphhopper11.country_camera_profile import Timings, compare_profiles, profile_app
from prototypes.graphhopper11.isolated_app import Refused
from test_gh11_country_browser import country_app, country, native_camera, PASSWORD  # noqa: F401
from test_gh11_compiled_runner import compiled  # noqa: F401


def test_nested_wall_times_are_not_double_counted():
    now = [0.0]
    recorder = Timings(lambda: now[0])
    recorder.phase = 'route'
    with recorder.measure('outer'):
        now[0] = 2
        with recorder.measure('inner'):
            now[0] = 5
        now[0] = 9
    rows = {row['operation']: row for row in recorder.report()}
    assert rows['outer'] == dict(phase='route', operation='outer', calls=1, failures=0,
                                 inclusive_s=9, exclusive_s=6)
    assert rows['inner']['inclusive_s'] == rows['inner']['exclusive_s'] == 3
    assert recorder.stack == []


@pytest.mark.parametrize('instance_method', [False, True])
def test_wrappers_preserve_arguments_result_identity_and_original_attribute(instance_method):
    class Worker:
        def execute(self, *args, **kwargs):
            return args, kwargs
    worker = Worker()
    result = {'marker': object()}
    if instance_method:
        worker.execute = Mock(return_value=result)
    original_dict = dict(vars(worker))
    recorder = Timings()
    with recorder.wrap(worker, 'execute', 'native'):
        returned = worker.execute('fixture', output='scratch')
        if instance_method:
            assert returned is result
            original_dict['execute'].assert_called_once_with('fixture', output='scratch')
        else:
            assert returned == (('fixture',), {'output': 'scratch'})
    assert vars(worker) == original_dict
    assert recorder.report()[0]['calls'] == 1


def test_failure_is_propagated_and_wrapper_restored():
    class Worker:
        def execute(self):
            raise ValueError('sentinel')
    worker = Worker()
    recorder = Timings()
    with pytest.raises(ValueError, match='sentinel'):
        with recorder.wrap(worker, 'execute', 'native'):
            worker.execute()
    assert vars(worker) == {}
    assert recorder.stack == []
    assert recorder.report()[0]['failures'] == 1


def test_native_metrics_are_observations_and_do_not_rewrite_report():
    raw = dict(graph_load_ms=12, cases=[dict(query_ms=float('nan')), dict(query_ms=4)])
    worker = Mock()
    worker.execute = Mock(return_value=raw)
    recorder = Timings()
    with recorder.wrap(worker, 'execute', 'batch', native_report=True):
        assert worker.execute() is raw
    assert recorder.native_reports == [dict(phase='setup', graph_load_ms=12, case_query_ms=[None, 4])]
    assert math.isnan(raw['cases'][0]['query_ms'])  # Original report is untouched.


def test_cli_input_failure_refuses_without_disclosing_paths_or_traceback(tmp_path):
    sensitive = tmp_path / 'private-operator-directory'
    command = [sys.executable, '-m', 'prototypes.graphhopper11.country_camera_profile']
    for field in ('jar', 'graph', 'source', 'config', 'registry'):
        command += ['--' + field, str(sensitive)]
    for field in ('source-sha256', 'config-sha256', 'graph-version'):
        command += ['--' + field, '0' * 64]
    result = subprocess.run(command + ['--case-id', 'selected'], capture_output=True, text=True, timeout=10)
    assert result.returncode == 1 and not result.stderr
    report = json.loads(result.stdout)
    assert report['status'] == 'REFUSED' and report['navigation_allowed'] is False
    assert str(sensitive) not in result.stdout


def test_real_country_request_profiles_fresh_work_and_restores_all_methods(country_app):
    bridge = country_app.extensions['gh11_bridge']
    before_country = dict(vars(bridge))
    before_native = dict(vars(bridge._native))
    report = profile_app(country_app, password=PASSWORD, case_id='country_east')
    assert report['status'] == 'PASS_SELECTED_COUNTRY_PROFILE'
    assert report['counts'] == dict(java_route_batch=2, selected_way_scan=1, independent_result_validation=2)
    assert report['forbidden_traversals'] == 0 and report['candidate_count'] >= 1
    assert report['policy_and_route_s'] > 0
    assert len(report['native_reported_timings']) == 2
    assert len(report['scan_native_reported_timings']) == 1
    assert report['native_phase_timings_available'] is True
    for row in report['native_reported_timings'] + report['scan_native_reported_timings']:
        assert row['native_phase_timings_ms']['main_to_report_ms'] >= row['graph_load_ms'] >= 0
        assert row['transport_wrapper_wall_s'] >= row['native_phase_timings_ms']['main_to_report_ms'] / 1000
    assert all(len(row['association_query_ms']) == 2 for row in report['native_reported_timings'])
    for row in report['native_reported_timings']:
        assert all(value is not None and value >= 0 for value in row['association_query_ms'])
        assert row['native_phase_timings_ms']['associations_ms'] + .01 >= sum(row['association_query_ms'])
    assert all(row['graph_load_ms'] >= 0 for row in report['native_reported_timings'])
    assert sum(row['calls'] for row in report['timings'] if row['operation'] == 'native_identity_revalidation') > 1
    assert report['navigation_allowed'] is False and report['production_migration'] == 'NO_GO'
    assert vars(bridge) == before_country and vars(bridge._native) == before_native
    bridge.verify(check_source=True)


@pytest.mark.parametrize('damage', ['comparable_route_sha256','graph_version','source_version','request_sha256','config_sha256','registry_sha256','case_id','counts','forbidden_traversals','navigation_allowed','status'])
def test_comparison_refuses_changed_evidence_or_permissions(damage):
    source = dict(status='PASS_SELECTED_COUNTRY_PROFILE', comparable_route_sha256='a'*64,
                  graph_version='b'*64, source_version='c'*64, request_sha256='d'*64,
                  config_sha256='e'*64, registry_sha256='f'*64, case_id='selected', counts=dict(java_route_batch=2, selected_way_scan=1, independent_result_validation=2),
                  forbidden_traversals=0, policy_and_route_s=10,
                  navigation_allowed=False, production_migration='NO_GO')
    compiled = copy.deepcopy(source)
    compiled[damage] = True if damage=='navigation_allowed' else 1 if damage=='forbidden_traversals' else {} if damage=='counts' else 'changed'
    with pytest.raises(Refused, match='compiled_profile_equivalence_refused'):
        compare_profiles(source, compiled, 1)


def test_equivalent_comparison_does_not_assert_a_speedup():
    source = dict(status='PASS_SELECTED_COUNTRY_PROFILE', comparable_route_sha256='a'*64,
                  graph_version='b'*64, source_version='c'*64, request_sha256='d'*64,
                  config_sha256='e'*64, registry_sha256='f'*64, case_id='selected', counts=dict(java_route_batch=2, selected_way_scan=1, independent_result_validation=2),
                  forbidden_traversals=0, policy_and_route_s=10,
                  navigation_allowed=False, production_migration='NO_GO')
    compiled = dict(source, policy_and_route_s=12)
    result = compare_profiles(source, compiled, 1)
    assert result['observed_request_delta_s'] == -2
    assert result['representative_latency_or_capacity_proven'] is False



def test_native_phase_metrics_are_bounded_diagnostics_not_private_payload():
    recorder = Timings()
    raw = dict(graph_load_ms=10, cases=[dict(query_ms=3)], associations=[dict(query_ms=100)],
               native_phase_timings_ms=dict(main_to_report_ms=200, graph_load_ms=10,
                                           config_fixture_ms=float('nan'), private_payload='must not print'))
    result = recorder.native_metrics(raw, .3)
    assert result['association_query_ms'] == [100] and result['case_query_ms'] == [3]
    assert result['native_phase_timings_ms'] == dict(main_to_report_ms=200, graph_load_ms=10, config_fixture_ms=None)
    assert result['outside_main_to_report_s'] == .1
    assert 'must not print' not in json.dumps(result)
    assert math.isnan(raw['native_phase_timings_ms']['config_fixture_ms'])


@pytest.mark.parametrize('wire', [b'not a report', b'VOYAGR_GH11_REGRESSION not json', b'VOYAGR_GH11_REGRESSION []',
                                  b'VOYAGR_GH11_REGRESSION {}\nVOYAGR_GH11_REGRESSION {}'])
def test_missing_scan_telemetry_never_changes_transport_result(wire):
    worker = Mock()
    original = dict(returncode=0, reason=None, output=wire)
    execute = Mock(return_value=original)
    worker.execute = execute
    recorder = Timings()
    with recorder.wrap(worker, 'execute', 'scan', scan_report=True):
        assert worker.execute('command', timeout=120) is original
    assert recorder.scan_reports == [] and worker.execute is execute
    execute.assert_called_once_with('command', timeout=120)


def test_scan_telemetry_is_separate_and_preserves_native_output():
    worker = Mock()
    raw = dict(graph_load_ms=20, audit_only=True, native_phase_timings_ms=dict(
        selected_inventory_ms=30, main_to_report_ms=70))
    wire = b'VOYAGR_GH11_REGRESSION ' + json.dumps(raw).encode()
    original = dict(returncode=0, reason=None, output=wire)
    worker.execute = Mock(return_value=original)
    recorder = Timings()
    with recorder.wrap(worker, 'execute', 'scan', scan_report=True):
        assert worker.execute() is original
    assert recorder.native_reports == [] and len(recorder.scan_reports) == 1
    assert recorder.scan_reports[0]['native_phase_timings_ms']['selected_inventory_ms'] == 30
    assert original['output'] is wire


def test_route_batch_requires_explicit_compiled_scoped_country_factory():
    from prototypes.graphhopper11.isolated_app import create_app
    from prototypes.graphhopper11.country_camera_bridge import RegisteredCountryCameraBridge
    with pytest.raises(ValueError, match='explicit_isolated_country_factory_required'):
        create_app({}, password=PASSWORD, country_batch_routes=True)
    for options in ({}, dict(compiled_runner=object()), dict(request_identity_scope=True),
                    dict(compiled_runner=object(), request_identity_scope=True, batch_routes=1)):
        with pytest.raises(Refused, match='country_batch_requires_compiled_request_scope'):
            RegisteredCountryCameraBridge({}, expected={}, isolated=True,
                **dict(dict(batch_routes=True), **options))


def test_batch_split_rejects_missing_extra_cases_and_preserves_envelope(tmp_path, monkeypatch):
    from prototypes.graphhopper11.country_camera_bridge import RegisteredCountryCameraBridge
    bridge = object.__new__(RegisteredCountryCameraBridge)
    bridge._registry = {'cases': [], 'associations': [{'id': 'a'}]}
    native = Mock(); bridge._native = native
    baseline = dict(id='public', alternatives=False)
    excluded = dict(baseline, blocked_associations=['a'])
    def execute(path, directory):
        fixture = json.loads(path.read_text())
        assert fixture['cases'] == [dict(baseline, include_path_data=True), dict(excluded, include_path_data=True)]
        return dict(cases=[{'marker': 'baseline'}, {'marker': 'excluded'}], associations=[{'id': 'a'}],
                    engine_version='11.1', all_available_graph_checks_passed=True)
    native._execute.side_effect = execute
    first, second = bridge._execute_pair(baseline, excluded)
    assert first['cases'] == [{'marker': 'baseline'}] and second['cases'] == [{'marker': 'excluded'}]
    assert first['associations'] == second['associations'] == [{'id': 'a'}]
    assert first['all_available_graph_checks_passed'] is True
    assert bridge._registry['cases'] == [] and native._execute.call_count == 1
    for rows in (None, [], [{}], [{}, {}, {}]):
        native._execute.side_effect = None
        native._execute.return_value = dict(cases=rows)
        with pytest.raises(Refused, match='country_batch_case_contract'):
            bridge._execute_pair(baseline, excluded)


def test_real_route_pair_shares_setup_preserves_two_validations_and_repeats_freshly(country_app, compiled, monkeypatch):
    from prototypes.graphhopper11.isolated_app import create_app
    bridge = country_app.extensions['gh11_bridge']
    options = dict(password=PASSWORD, country_expected=bridge.expected, isolated_country=True,
                   country_compiled_runner=compiled, country_request_identity_scope=True)
    separate = create_app(bridge._native.manifest, **options)
    batched = create_app(bridge._native.manifest, country_batch_routes=True, **options)
    one = profile_app(separate, password=PASSWORD, case_id='country_east')
    two = profile_app(batched, password=PASSWORD, case_id='country_east')
    assert compare_profiles(one, two, compiled.compilation_s, batch_comparison=True)['equivalent_selected_routes'] is True
    assert two['counts'] == dict(java_route_batch=1, selected_way_scan=1, independent_result_validation=2)
    assert two['native_phase_timings_available'] is True
    assert len(two['native_reported_timings'][0]['case_query_ms']) == 2
    assert len(two['native_reported_timings'][0]['association_query_ms']) == 2
    again = profile_app(batched, password=PASSWORD, case_id='country_east')
    assert again['counts'] == two['counts'] and again['comparable_route_sha256'] == two['comparable_route_sha256']
    native = batched.extensions['gh11_bridge']._native
    pair = batched.extensions['gh11_bridge']
    captured = []
    original = native._execute
    def capture(*args):
        result = original(*args); captured.append(result); return result
    with monkeypatch.context() as patch:
        patch.setattr(native, '_execute', capture)
        profile_app(batched, password=PASSWORD, case_id='country_east')
    report = captured[0]
    baseline = dict(pair.cases['country_east'], alternatives=False)
    baseline.pop('blocked_associations')
    excluded = pair.cases['country_east']
    # Neither result can masquerade as the other, despite their same registered ID.
    for row, case in ((report['cases'][1], baseline), (report['cases'][0], excluded)):
        with pytest.raises(Refused):
            native.validate(dict(report, cases=[row]), case)
    for position in (0, 1):
        damaged = copy.deepcopy(report)
        damaged['cases'][position]['candidates'][0]['geometry']['coordinates'] = []
        with pytest.raises(Refused):
            native.validate(dict(damaged, cases=[damaged['cases'][position]]), (baseline, excluded)[position])
    import base64
    adapter = batched.extensions['gh11_app_request_bridge']
    references = []
    calculate = adapter.calculate
    def capture_reference(*args, **kwargs):
        result = calculate(*args, **kwargs)
        references.append(result['plan_reference'])
        return result
    with monkeypatch.context() as patch:
        patch.setattr(adapter, 'calculate', capture_reference)
        profile_app(batched, password=PASSWORD, case_id='country_east')
    client = batched.test_client()
    headers = {'Authorization': 'Basic ' + base64.b64encode(('prototype:' + PASSWORD).encode()).decode()}
    with monkeypatch.context() as patch:
        execute = Mock(wraps=native._execute)
        validate = Mock(wraps=native.validate)
        scan = Mock(wraps=pair._scan)
        patch.setattr(native, '_execute', execute)
        patch.setattr(native, 'validate', validate)
        patch.setattr(pair, '_scan', scan)
        response = client.post('/api/prototype/app-restore', json=references[0], headers=headers)
        assert response.status_code == 200 and response.get_json()['navigation_allowed'] is False
        assert response.get_json()['plan_reference'] == references[0]
        assert (execute.call_count, validate.call_count, scan.call_count) == (1, 2, 1)
    with monkeypatch.context() as patch:
        execute = Mock(side_effect=AssertionError('guard refusal must not execute Java'))
        patch.setattr(native, '_execute', execute)
        stale = copy.deepcopy(references[0]); stale['graph_version'] = '0' * 64
        response = client.post('/api/prototype/app-restore', json=stale, headers=headers)
        assert response.status_code == 409
        execute.assert_not_called()
    for fault in ('baseline_geometry', 'excluded_geometry', 'swapped', 'missing', 'envelope', 'timeout'):
        damaged = copy.deepcopy(report)
        if fault.endswith('_geometry'):
            index = 0 if fault.startswith('baseline') else 1
            damaged['cases'][index]['candidates'][0]['geometry']['coordinates'] = []
        elif fault == 'swapped':
            damaged['cases'].reverse()
        elif fault == 'missing':
            damaged['cases'].pop()
        elif fault == 'envelope':
            damaged['all_available_graph_checks_passed'] = False
        with monkeypatch.context() as patch:
            # Explicit transport fault injection; happy-path scans above remain real.
            patch.setattr(pair, '_scan', Mock(return_value=copy.deepcopy(pair._proof)))
            execute = Mock(side_effect=Refused('transport_timeout')) if fault == 'timeout' else Mock(return_value=damaged)
            patch.setattr(native, '_execute', execute)
            response = client.post('/api/prototype/app-restore', json=references[0], headers=headers)
            assert response.status_code != 200 and response.get_json()['navigation_allowed'] is False
            assert not response.get_json().get('candidates')
            assert execute.call_count == 1  # No retry/fallback or partial success.
        assert native._identity_scope.get() is None
    assert native._identity_scope.get() is None
    pair._batch_routes = False
    with pytest.raises(Refused, match='country_context_changed'):
        pair.verify()


@pytest.mark.parametrize('damage', ['validation_count', 'scan_count', 'batch_count', 'trace', 'scope', 'mode'])
def test_batch_comparison_requires_exact_fresh_work_and_equivalent_evidence(damage):
    first = dict(status='PASS_SELECTED_COUNTRY_PROFILE', comparable_route_sha256='a'*64,
                 graph_version='b'*64, source_version='c'*64, request_sha256='d'*64,
                 config_sha256='e'*64, registry_sha256='f'*64, case_id='selected',
                 counts=dict(java_route_batch=2, selected_way_scan=1, independent_result_validation=2),
                 batch_routes=False, request_identity_scope=True, forbidden_traversals=0,
                 policy_and_route_s=10, navigation_allowed=False, production_migration='NO_GO')
    second = copy.deepcopy(first)
    second.update(batch_routes=True, counts=dict(first['counts'], java_route_batch=1))
    assert compare_profiles(first, second, 1, batch_comparison=True)['equivalent_selected_routes'] is True
    if damage.endswith('_count'):
        key = {'validation_count': 'independent_result_validation', 'scan_count': 'selected_way_scan',
               'batch_count': 'java_route_batch'}[damage]
        second['counts'][key] = 0
    elif damage == 'trace':
        second['comparable_route_sha256'] = '0' * 64
    elif damage == 'scope':
        second['request_identity_scope'] = False
    else:
        second['batch_routes'] = False
    with pytest.raises(Refused, match='compiled_profile_equivalence_refused'):
        compare_profiles(first, second, 1, batch_comparison=True)


def repeated_fixture():
    return dict(status='PASS_SELECTED_COUNTRY_PROFILE', comparable_route_sha256='a'*64,
                graph_version='b'*64, source_version='c'*64, request_sha256='d'*64,
                config_sha256='e'*64, registry_sha256='f'*64, case_id='selected',
                counts=dict(java_route_batch=2, selected_way_scan=1, independent_result_validation=2),
                batch_routes=False, request_identity_scope=True, forbidden_traversals=0,
                policy_and_route_s=10, navigation_allowed=False, production_migration='NO_GO')


def test_repeated_batch_alternates_order_and_reports_paired_distributions():
    from prototypes.graphhopper11.country_camera_profile import repeat_route_batch
    runner = Mock(compilation_s=1.0, preparation_s=2.0)
    calls = []
    values = iter([10, 8, 12, 11, 9, 6, 7, 8])
    def run(actual_runner, **options):
        assert actual_runner is runner and options['request_identity_scope'] is True
        calls.append(options['batch_routes'])
        result = repeated_fixture()
        result.update(batch_routes=options['batch_routes'], policy_and_route_s=next(values))
        if options['batch_routes']:
            result['counts']['java_route_batch'] = 1
        return result
    report = repeat_route_batch(run, runner, 4)
    assert calls == [False, True, True, False, False, True, True, False]
    assert report['repetitions_per_mode'] == 4 and report['batched_faster_pair_count'] == 3
    assert report['policy_and_route_distribution']['separate_routes'] == dict(min_s=8, median_s=9.5, max_s=11)
    assert report['policy_and_route_distribution']['batched_routes'] == dict(min_s=6, median_s=7.5, max_s=12)
    assert report['paired_delta_distribution'] == dict(min_s=-1, median_s=1.5, max_s=3)
    assert report['samples'][1]['run_order'] == ['batched_routes', 'separate_routes']
    assert report['representative_latency_or_capacity_proven'] is False
    assert 'read_only_input_mounts_verified' not in report  # Only the CLI verifies mounts.


@pytest.mark.parametrize('damage', ['cross_pair_trace', 'count', 'mode', 'nan', 'negative', 'boolean', 'exception'])
def test_repeated_batch_refuses_any_damaged_sample_without_partial_summary(damage):
    from prototypes.graphhopper11.country_camera_profile import repeat_route_batch
    calls = []
    def run(runner, **options):
        calls.append(options['batch_routes'])
        result = repeated_fixture()
        result['batch_routes'] = options['batch_routes']
        if options['batch_routes']:
            result['counts']['java_route_batch'] = 1
        if len(calls) >= 3 and damage == 'cross_pair_trace':
            result['comparable_route_sha256'] = '9' * 64  # Second pair agrees internally but drifts from first.
        if len(calls) == 3:
            if damage == 'count': result['counts']['independent_result_validation'] = 1
            elif damage == 'mode': result['batch_routes'] = False
            elif damage == 'nan': result['policy_and_route_s'] = float('nan')
            elif damage == 'negative': result['policy_and_route_s'] = -1
            elif damage == 'boolean': result['policy_and_route_s'] = True
            elif damage == 'exception': raise Refused('injected_transport_failure')
        return result
    with pytest.raises(Refused):
        repeat_route_batch(run, Mock(compilation_s=1, preparation_s=2), 4)
    assert 3 <= len(calls) <= 4


@pytest.mark.parametrize('count', [0, 1, 3, 5, 7, 100, True, '4'])
def test_repeated_batch_is_bounded_before_any_native_work(count):
    from prototypes.graphhopper11.country_camera_profile import repeat_route_batch
    run = Mock()
    with pytest.raises(Refused, match='route_batch_repetition_limit'):
        repeat_route_batch(run, Mock(), count)
    run.assert_not_called()


def test_repetition_cli_requires_batch_comparison():
    command = [sys.executable, '-m', 'prototypes.graphhopper11.country_camera_profile']
    for name in ('jar', 'graph', 'source', 'config', 'registry', 'source-sha256', 'config-sha256', 'graph-version', 'case-id'):
        command += ['--' + name, 'unused']
    result = subprocess.run(command + ['--route-batch-repetitions', '4'], capture_output=True, text=True, timeout=10)
    assert result.returncode == 2 and '--route-batch-repetitions requires --compare-route-batch' in result.stderr


def test_real_alternating_pairs_keep_equivalent_routes_and_fresh_work(country_app, compiled):
    from prototypes.graphhopper11.country_camera_profile import repeat_route_batch
    from prototypes.graphhopper11.isolated_app import create_app
    bridge = country_app.extensions['gh11_bridge']
    apps = []
    def run(runner, **options):
        app = create_app(bridge._native.manifest, password=PASSWORD, country_expected=bridge.expected,
                         isolated_country=True, country_compiled_runner=runner,
                         country_request_identity_scope=options['request_identity_scope'],
                         country_batch_routes=options['batch_routes'])
        apps.append(app)
        return profile_app(app, password=PASSWORD, case_id='country_east')
    report = repeat_route_batch(run, compiled, 2)
    assert report['status'] == 'PASS_ALTERNATING_ROUTE_BATCH_COMPARISON'
    assert len(apps) == 4 and len({id(app) for app in apps}) == 4
    assert [row['run_order'] for row in report['samples']] == [
        ['separate_routes', 'batched_routes'], ['batched_routes', 'separate_routes']]
    for pair in report['samples']:
        for mode, count in (('separate_routes', 2), ('batched_routes', 1)):
            result = pair[mode]
            assert result['counts'] == dict(java_route_batch=count, selected_way_scan=1, independent_result_validation=2)
            assert result['identity_verification_counts']['full_identity_revalidation'] == 4
            assert result['forbidden_traversals'] == 0 and result['navigation_allowed'] is False
    assert all(app.extensions['gh11_bridge']._native._identity_scope.get() is None for app in apps)
