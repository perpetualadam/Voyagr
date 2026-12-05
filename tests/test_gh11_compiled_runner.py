"""The opt-in reuses verified bytecode only; each JVM and validator still runs."""
import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from prototypes.graphhopper11 import compiled_runner as module
from prototypes.graphhopper11.compiled_runner import CompiledRunner
from prototypes.graphhopper11.isolated_app import create_app, Refused
from test_gh11_country_browser import country_app, country, native_camera, PASSWORD  # noqa: F401


@pytest.fixture(scope='module')
def compiled():
    jar = os.environ.get('GH11_PROTOTYPE_JAR')
    if not jar:
        pytest.skip('Pinned local GH11 runtime not supplied')
    with CompiledRunner(jar) as runner:
        yield runner


def test_compiled_factory_is_not_enabled_without_country_inputs():
    with pytest.raises(ValueError, match='explicit_isolated_country_factory_required'):
        create_app({}, password=PASSWORD, country_compiled_runner=object())


@pytest.mark.parametrize('damage', ['bytecode', 'missing', 'extra', 'symlink', 'permissions'])
def test_changed_class_inventory_refuses_before_execution(compiled, damage):
    target = compiled.classes / 'ReadOnlyRouteRegression.class'
    raw = target.read_bytes()
    extra = compiled.classes / 'unexpected.class'
    try:
        if damage == 'bytecode':
            target.chmod(0o600)
            target.write_bytes(raw[:8] + bytes([raw[8] ^ 1]) + raw[9:])
            target.chmod(0o400)
        elif damage == 'missing':
            target.unlink()
        elif damage == 'permissions':
            target.chmod(0o600)
        elif damage == 'symlink':
            extra.symlink_to(target)
        else:
            extra.write_text('not approved bytecode')
        with pytest.raises(Refused, match='compiled_runner_'):
            compiled.command('java', 1024, compiled.jar, '/config', '/graph', '/fixture')
    finally:
        if extra.exists() or extra.is_symlink():
            extra.unlink()
        if target.exists():
            target.chmod(0o600)
        target.write_bytes(raw)
        target.chmod(0o400)
    compiled.verify()


def test_source_change_refuses_instead_of_source_fallback(compiled, tmp_path, monkeypatch):
    changed = tmp_path / 'changed.java'
    changed.write_text('untrusted source')
    monkeypatch.setattr(module, 'RUNNER', changed)
    with pytest.raises(Refused, match='compiled_runner_changed'):
        compiled.command('java', 1024, compiled.jar, '/config', '/graph', '/fixture')


def test_command_is_bounded_and_uses_only_approved_classes(compiled, tmp_path):
    command = compiled.command('java', 1024, compiled.jar, '/config', '/graph', '/fixture')
    assert '-XX:ActiveProcessorCount=1' in command and '-Xmx1024m' in command
    assert command[-4:] == ['ReadOnlyRouteRegression', '/config', '/graph', '/fixture']
    assert str(module.RUNNER) not in command
    assert command[command.index('--class-path') + 1].split(os.pathsep) == [str(compiled.classes), str(compiled.jar)]
    other = tmp_path / 'other.jar'; other.write_text('untrusted')
    with pytest.raises(Refused, match='compiled_runner_transport_mismatch'):
        compiled.command('java', 1024, other, '/config', '/graph', '/fixture')
    with pytest.raises(Refused, match='compiled_runner_heap'):
        compiled.command('java', True, compiled.jar, '/config', '/graph', '/fixture')


def test_compilation_failure_does_not_leave_an_output_directory(tmp_path, monkeypatch):
    # This negative path is independent of a local JDK/JAR installation.
    scratch = tmp_path / 'scratch'; scratch.mkdir()
    resource = Mock(name=str(scratch))
    resource.name = str(scratch)
    resource.cleanup.side_effect = lambda: __import__('shutil').rmtree(scratch)
    monkeypatch.setattr(module.tempfile, 'TemporaryDirectory', lambda **_kw: resource)
    jar = tmp_path / 'gh.jar'; jar.write_text('fixture')
    java = tmp_path / 'java'; java.write_text('fixture')
    monkeypatch.setattr(module.shutil, 'which', lambda _name: str(java))
    real_digest = module.digest
    monkeypatch.setattr(module, 'digest', lambda path: module.JAR_SHA256 if Path(path) == jar else real_digest(path))
    monkeypatch.setattr(module, 'bounded_process', lambda *_a, **_kw: dict(reason='timeout', returncode=-9))
    with pytest.raises(Refused, match='compiled_runner_compile_failed'):
        CompiledRunner(jar)
    assert not scratch.exists()
    resource.cleanup.assert_called_once()


def test_context_cleanup_and_closed_runner_refusal(compiled):
    # One separate compilation checks lifecycle without closing the shared fixture.
    with CompiledRunner(compiled.jar) as runner:
        path = runner.classes
        assert path.is_dir()
    assert not path.exists()
    with pytest.raises(Refused, match='compiled_runner_closed'):
        runner.verify()


def test_real_source_compiled_requests_have_equivalent_routes_and_fresh_work(country_app, compiled):
    bridge = country_app.extensions['gh11_bridge']
    command = [sys.executable, '-m', 'prototypes.graphhopper11.country_camera_profile',
               '--compare-compiled-runner', '--case-id', 'country_east']
    for name, value in bridge._native.manifest['paths'].items():
        command += ['--' + name, value]
    for name, value in bridge.expected.items():
        command += ['--' + name.replace('_', '-'), value]
    completed = subprocess.run(command, capture_output=True, text=True, timeout=180)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    comparison = json.loads(completed.stdout)
    source, fast = comparison['source_launch'], comparison['compiled_launch']
    assert comparison['status'] == 'PASS_SOURCE_COMPILED_COMPARISON'
    assert comparison['equivalent_selected_routes'] is True
    assert source['policy_version'] != fast['policy_version']
    assert source['launch_mode'] == 'source' and fast['launch_mode'] == 'compiled'
    assert comparison['compiled_preparation_s'] >= comparison['compilation_s'] >= 0
    assert source['manifest_and_factory_startup_s'] > 0 and fast['manifest_and_factory_startup_s'] > 0
    assert fast['counts'] == source['counts'] == dict(java_route_batch=2, selected_way_scan=1, independent_result_validation=2)
    assert comparison['navigation_allowed'] is False and fast['forbidden_traversals'] == 0
    compiled.verify()
    print('Synthetic launch comparison:', json.dumps({
        'source_s': source['policy_and_route_s'], 'compiled_s': fast['policy_and_route_s'],
        'compile_s': comparison['compilation_s'], 'equivalent': comparison['equivalent_selected_routes']}))



def test_selected_scan_refuses_bytecode_changed_after_native_execution(country_app, compiled, monkeypatch):
    from prototypes.graphhopper11 import country_camera_pilot as pilot
    bridge = country_app.extensions['gh11_bridge']
    paths = bridge._native.manifest['paths']
    target = compiled.classes / 'ReadOnlyRouteRegression.class'
    raw = target.read_bytes()
    original = pilot.bounded_process
    calls = []
    def run_then_change(*args, **kwargs):
        result = original(*args, **kwargs)
        calls.append(args[0])
        target.chmod(0o600)
        target.write_bytes(raw[:8] + bytes([raw[8] ^ 1]) + raw[9:])
        target.chmod(0o400)
        return result
    monkeypatch.setattr(pilot, 'bounded_process', run_then_change)
    try:
        with pytest.raises(Refused, match='compiled_runner_changed'):
            pilot.run_pilot(jar=paths['jar'], config=paths['config'], graph=paths['graph'],
                            source=paths['source'], expected=bridge.expected, compiled_runner=compiled)
        assert len(calls) == 1
        assert 'ReadOnlyRouteRegression' in calls[0] and str(module.RUNNER) not in calls[0]
    finally:
        target.chmod(0o600)
        target.write_bytes(raw)
        target.chmod(0o400)
    compiled.verify()
