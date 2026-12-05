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
