"""Full boundary hashing, metadata drift, context ownership and real route equivalence."""
from contextvars import ContextVar, copy_context
import os
from pathlib import Path
import threading
import base64
import json
import subprocess
import sys
from unittest.mock import Mock

import pytest

from prototypes.graphhopper11.request_identity import RequestIdentity, metadata
from prototypes.graphhopper11.isolated_app import create_app, LocalJavaBridge, Refused
from prototypes.graphhopper11.country_camera_profile import profile_app, compare_profiles
from test_gh11_country_browser import country_app, country, native_camera, PASSWORD  # noqa: F401
from test_gh11_compiled_runner import compiled  # noqa: F401


def fixture_scope(tmp_path):
    root = tmp_path / 'graph'; root.mkdir()
    path = root / 'edges'; path.write_bytes(b'original')
    memory = {'identity': 'original'}
    full = Mock()
    scope = RequestIdentity(full, lambda: metadata([], [root]), lambda: dict(memory))
    return scope, full, root, path, memory


def test_nested_checks_do_not_repeat_full_hashes_and_finish_does(tmp_path):
    scope, full, _, _, _ = fixture_scope(tmp_path)
    scope.start()
    for _ in range(10):
        scope.check()
    assert full.call_count == 1
    scope.finish()
    assert full.call_count == 2 and scope.active is False
    with pytest.raises(Refused, match='closed'):
        scope.check()


@pytest.mark.parametrize('change', ['write','replace','extra','symlink','memory','write_restore','directory_restore'])
def test_changes_refuse_and_final_full_hash_still_runs(tmp_path, change):
    scope, full, root, path, memory = fixture_scope(tmp_path)
    original_stat = path.stat()
    scope.start()
    if change == 'write':
        path.write_bytes(b'changed!')
    elif change == 'replace':
        path.unlink(); path.write_bytes(b'original')
    elif change == 'extra':
        (root / 'extra').write_bytes(b'not expected')
    elif change == 'symlink':
        path.unlink(); path.symlink_to(tmp_path / 'external')
    elif change == 'memory':
        memory['identity'] = 'different'
    elif change == 'write_restore':
        path.write_bytes(b'changed!'); path.write_bytes(b'original')
        os.utime(path, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
    else:
        extra = root / 'temporary'; extra.write_bytes(b'x'); extra.unlink()
    with pytest.raises(Refused, match='request_identity_'):
        scope.check()
    with pytest.raises(Refused, match='request_identity_'):
        scope.finish()
    assert full.call_count == 2 and scope.active is False


def test_change_during_initial_full_hash_refuses(tmp_path):
    scope, full, _, path, _ = fixture_scope(tmp_path)
    full.side_effect = lambda: path.write_bytes(b'changed!')
    with pytest.raises(Refused, match='changed'):
        scope.start()
    assert scope.active is False


def test_final_full_hash_failure_is_not_hidden_by_metadata(tmp_path):
    scope, full, _, _, _ = fixture_scope(tmp_path)
    scope.start()
    full.side_effect = Refused('full_hash_changed')
    with pytest.raises(Refused, match='full_hash_changed'):
        scope.finish()
    assert scope.active is False


def test_metadata_budget_is_bounded(tmp_path):
    root = tmp_path / 'graph'; root.mkdir()
    for index in range(3):
        (root / str(index)).write_bytes(b'x')
    with pytest.raises(Refused, match='inventory_budget'):
        metadata([], [root], limit=2)


def test_scope_flag_requires_explicit_country_factory():
    with pytest.raises(ValueError, match='explicit_isolated_country_factory_required'):
        create_app({}, password=PASSWORD, country_request_identity_scope=True)


def test_real_compiled_strict_and_request_scoped_requests_remain_equivalent(country_app, compiled, monkeypatch):
    bridge = country_app.extensions['gh11_bridge']
    strict = create_app(bridge._native.manifest, password=PASSWORD, country_expected=bridge.expected,
                        isolated_country=True, country_compiled_runner=compiled)
    scoped = create_app(bridge._native.manifest, password=PASSWORD, country_expected=bridge.expected,
                        isolated_country=True, country_compiled_runner=compiled,
                        country_request_identity_scope=True)
    captured = []
    adapter = scoped.extensions['gh11_app_request_bridge']
    original_calculate = adapter.calculate
    def capture_reference(*args, **kwargs):
        result = original_calculate(*args, **kwargs)
        captured.append(result['plan_reference'])
        return result
    monkeypatch.setattr(adapter, 'calculate', capture_reference)
    first = profile_app(strict, password=PASSWORD, case_id='country_east')
    second = profile_app(scoped, password=PASSWORD, case_id='country_east')
    report = compare_profiles(first, second, compiled.compilation_s, compiled.preparation_s)
    assert report['equivalent_selected_routes'] is True
    assert first['policy_version'] != second['policy_version']
    assert second['identity_verification_counts']['full_identity_revalidation'] == 4
    assert first['identity_verification_counts']['full_identity_revalidation'] > 4
    assert scoped.extensions['gh11_bridge']._native._identity_scope.get() is None
    assert second['counts'] == dict(java_route_batch=2, selected_way_scan=1, independent_result_validation=2)
    client = scoped.test_client()
    headers = {'Authorization': 'Basic ' + base64.b64encode(('prototype:' + PASSWORD).encode()).decode()}
    cases = client.get('/api/prototype/cases', headers=headers).get_json()
    versions = client.get('/api/prototype/versions', headers=headers).get_json()
    body = dict(case_id='country_east', app_request=cases['case_requests']['country_east'], **{
        key: versions[key] for key in ('graph_version','source_version','policy_version')})
    native = scoped.extensions['gh11_bridge']._native
    with monkeypatch.context() as patch:
        execute = Mock(side_effect=AssertionError('refusal must not execute Java'))
        patch.setattr(native, '_execute', execute)
        for fault in ('unsupported', 'stale'):
            changed = dict(body)
            if fault == 'unsupported':
                changed['app_request'] = dict(body['app_request'], avoid_unpaved=True)
            else:
                changed['graph_version'] = '0'*64
            response = client.post('/api/prototype/app-route', json=changed, headers=headers)
            assert response.status_code == (422 if fault == 'unsupported' else 409)
            assert response.get_json()['navigation_allowed'] is False
            assert native._identity_scope.get() is None
        execute.assert_not_called()
    with monkeypatch.context() as patch:
        execute = Mock(wraps=native._execute)
        full = Mock(wraps=native._verify_full)
        patch.setattr(native, '_execute', execute)
        patch.setattr(native, '_verify_full', full)
        response = client.post('/api/prototype/app-restore', json=captured[0], headers=headers)
        assert response.status_code == 200
        assert response.get_json()['navigation_allowed'] is False
        assert response.get_json()['plan_reference'] == captured[0]
        assert execute.call_count == 2 and full.call_count == 2
        assert native._identity_scope.get() is None




def stub_owner():
    owner = object.__new__(LocalJavaBridge)
    owner.manifest = {'fixed': True}
    owner._compiled_runner = None
    owner._compiled_identity = None
    owner._identity_scope = ContextVar('test_request_identity', default=None)
    owner._request_metadata = lambda _extra=(): {}
    owner._verify_full = Mock()
    return owner


def test_nested_scope_and_error_cleanup_never_reuse_across_requests():
    owner = stub_owner()
    with owner.request_scope():
        active = owner._identity_scope.get()
        with owner.request_scope():
            owner.verify()
            assert owner._identity_scope.get() is active
        assert owner._verify_full.call_count == 1
    assert owner._verify_full.call_count == 2 and owner._identity_scope.get() is None
    with pytest.raises(ValueError, match='fault'):
        with owner.request_scope():
            owner.verify()
            raise ValueError('fault')
    assert owner._verify_full.call_count == 4 and owner._identity_scope.get() is None
    owner.verify()
    assert owner._verify_full.call_count == 5


def test_another_thread_cannot_borrow_an_active_request_scope():
    owner = stub_owner()
    errors = []
    with owner.request_scope():
        main = owner._identity_scope.get()
        def worker():
            try:
                assert owner._identity_scope.get() is None
                with owner.request_scope():
                    assert owner._identity_scope.get() is not main
                    owner.verify()
                assert owner._identity_scope.get() is None
            except BaseException as error:
                errors.append(error)
        thread = threading.Thread(target=worker)
        thread.start(); thread.join(timeout=5)
        assert not thread.is_alive() and errors == []
        assert owner._identity_scope.get() is main
    assert owner._identity_scope.get() is None and owner._verify_full.call_count == 4


@pytest.mark.parametrize('mutation', ['persisted', 'restored', 'country_context'])
def test_http_never_returns_route_after_graph_mutation_at_response_boundary(country_app, compiled, monkeypatch, mutation):
    base = country_app.extensions['gh11_bridge']
    app = create_app(base._native.manifest, password=PASSWORD, country_expected=base.expected,
                     isolated_country=True, country_compiled_runner=compiled,
                     country_request_identity_scope=True)
    bridge = app.extensions['gh11_bridge']
    adapter = app.extensions['gh11_app_request_bridge']
    client = app.test_client()
    headers = {'Authorization': 'Basic ' + base64.b64encode(('prototype:' + PASSWORD).encode()).decode()}
    cases = client.get('/api/prototype/cases', headers=headers).get_json()
    versions = client.get('/api/prototype/versions', headers=headers).get_json()
    body = dict(case_id='country_east', app_request=cases['case_requests']['country_east'], **{
        key: versions[key] for key in ('graph_version','source_version','policy_version')})
    root = Path(bridge._native.manifest['paths']['graph'])
    name = next(iter(bridge._native.manifest['graph_files']))
    path = root / name
    raw, info = path.read_bytes(), path.stat()
    original = adapter.calculate
    original_coverage = bridge._proof['coverage']
    full = Mock(wraps=bridge._native._verify_full)
    monkeypatch.setattr(bridge._native, '_verify_full', full)
    def calculate_then_mutate(*args, **kwargs):
        result = original(*args, **kwargs)
        if mutation == 'country_context':
            bridge._proof['coverage'] = 'changed'
            return result
        path.write_bytes(raw + b'fault')
        if mutation == 'restored':
            path.write_bytes(raw)
            os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns))
        return result
    monkeypatch.setattr(adapter, 'calculate', calculate_then_mutate)
    try:
        response = client.post('/api/prototype/app-route', json=body, headers=headers)
        assert response.status_code in (409, 422)
        report = response.get_json()
        assert report['success'] is False and report['navigation_allowed'] is False
        assert 'candidates' not in report and 'app_preview' not in report
        assert full.call_count == 2  # Initial and final full verification both attempted.
        assert bridge._native._identity_scope.get() is None
    finally:
        if mutation != 'country_context':
            path.write_bytes(raw)
            os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns))
        bridge._proof['coverage'] = original_coverage
    bridge.verify(check_source=True)



@pytest.mark.parametrize('mode', ['--compare-request-identity', '--compare-route-batch'])
def test_snapshot_cli_requires_readonly_input_mounts_before_profiling(tmp_path, mode):
    if os.statvfs(tmp_path).f_flag & os.ST_RDONLY:
        pytest.skip('Requires a writable disposable fixture')
    command = [sys.executable, '-m', 'prototypes.graphhopper11.country_camera_profile',
               mode, '--case-id', 'selected']
    for name in ('jar','graph','config','source','registry'):
        path = tmp_path / name; path.write_bytes(b'fixture')
        command += ['--' + name, str(path)]
    for name in ('source-sha256','config-sha256','graph-version'):
        command += ['--' + name, '0'*64]
    result = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert result.returncode == 1 and not result.stderr
    report = json.loads(result.stdout)
    assert report['status'] == 'REFUSED' and report['stage'] == 'readonly_inputs'
    assert report['navigation_allowed'] is False and str(tmp_path) not in result.stdout



def test_copied_context_in_another_thread_cannot_reuse_the_snapshot():
    owner = stub_owner()
    results = []
    with owner.request_scope():
        copied = copy_context()
        def worker():
            try:
                copied.run(owner.verify)
            except Refused:
                results.append('refused')
        thread = threading.Thread(target=worker)
        thread.start(); thread.join(timeout=5)
        assert not thread.is_alive() and results == ['refused']
    assert owner._identity_scope.get() is None and owner._verify_full.call_count == 2


def test_another_http_request_cannot_borrow_the_snapshot_in_the_same_thread():
    from flask import Flask
    owner = stub_owner()
    app = Flask(__name__)
    with app.test_request_context('/first'):
        with owner.request_scope():
            owner.verify()
            with app.test_request_context('/other'):
                with pytest.raises(Refused, match='request_identity_changed'):
                    owner.verify()
            owner.verify()
    assert owner._identity_scope.get() is None and owner._verify_full.call_count == 2
