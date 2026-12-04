"""Registered app connection on retained graph; fresh native and refusal controls."""
import copy
import json
import importlib.util
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

from flask import Flask
import pytest

from prototypes.graphhopper11.country_camera_bridge import RegisteredCountryCameraBridge
from prototypes.graphhopper11.isolated_app import build_manifest, Refused, PolicyRefused
# Load the real guarded module without running voyagr.services.__init__, which
# initializes unrelated production configuration/engine dependencies. The native
# workflow deliberately installs only pytest and Flask. Full-package handler
# integration remains covered by test_gh11_route_handler.py in backend CI.
_HANDLER_PATH = Path(__file__).resolve().parents[1] / 'voyagr/services/routing/gh11_preview.py'
_SPEC = importlib.util.spec_from_file_location('gh11_country_guarded_handler', _HANDLER_PATH)
_HANDLER = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_HANDLER)
install_registered_preview = _HANDLER.install_registered_preview
maybe_registered_preview = _HANDLER.maybe_registered_preview
from test_gh11_camera_association import native_camera  # noqa: F401


def registry():
    associations = []
    points = [[0, .004], [0, .01], [0, .016]]
    for name, visits in [('east_camera', points), ('west_camera', list(reversed(points)))]:
        associations.append(dict(id=name, points=visits, expected_osm_way_ids=[10], max_snap_distance_m=1))
    return dict(country_camera_relations=dict(east_camera=500, west_camera=501), associations=associations,
                cases=[dict(id='country_east', points=[[0, 0], [0, .02]], alternatives=True,
                            max_snap_distance_m=1, blocked_associations=['east_camera', 'west_camera'])])


def body():
    return dict(start='0,0', end='0,0.02', avoid_caz=False,
                avoidance_requirements=[dict(category='speed_cameras', enabled=True, mode='mandatory')],
                avoidance_mode='mandatory', routing_mode='auto', vehicle_type='petrol_diesel')


@pytest.fixture(scope='module')
def country(native_camera, tmp_path_factory):
    bridge, _, _, _ = native_camera
    paths = bridge.manifest['paths']
    root = tmp_path_factory.mktemp('country-app')
    path = root / 'registry.json'; path.write_text(json.dumps(registry()))
    manifest = build_manifest(jar=paths['jar'], graph=paths['graph'], config=paths['config'],
                              source=paths['source'], registry=path)
    expected = dict(source_sha256=manifest['source_version'], config_sha256=manifest['hashes']['config'],
                    graph_version=manifest['graph_version'])
    return RegisteredCountryCameraBridge(manifest, expected=expected, isolated=True)


@pytest.fixture(scope='module')
def accepted(country):
    captured = []
    original = country._native._execute
    def capture(*args):
        report = original(*args); captured.append(copy.deepcopy(report)); return report
    country._native._execute = capture
    try:
        app = Flask(__name__)
        adapter = country.app_bridge()
        install_registered_preview(app, adapter, isolated=True, case_id='country_east')
        results, errors = [], []
        calculate = adapter.calculate
        def record(*args, **kwargs):
            try:
                result = calculate(*args, **kwargs)
            except Exception as error:
                errors.append(repr(error)); raise
            results.append(copy.deepcopy(result)); return result
        adapter.calculate = record
        app.add_url_rule('/route', view_func=maybe_registered_preview, methods=['POST'])
        response = app.test_client().post('/route', json=body())
        assert response.status_code == 200, (response.get_json(), errors)
        return response.get_json(), captured, results[0]
    finally:
        country._native._execute = original


def test_requires_explicit_isolated_construction_before_files():
    with pytest.raises(Refused, match='isolated_factory_required'):
        RegisteredCountryCameraBridge({}, expected={})


def test_real_handler_retains_policy_and_independently_checked_candidates(country, accepted):
    payload, captured, _ = accepted
    assert len(captured) == 2  # real baseline and excluded request, not a saved result
    assert payload['success'] and payload['navigation_allowed'] is False
    assert payload['automatic_selection_allowed'] is False
    assert 1 <= len(payload['routes']) <= 3
    blocked = set(captured[-1]['cases'][0]['blocked_edge_keys'])
    assert any(blocked.intersection(c['directed_edge_keys'])
               for c in captured[0]['cases'][0]['candidates'])
    for route in payload['routes']:
        evidence = route['gh11_evidence']
        assert not blocked.intersection(evidence['directed_edge_keys'])
        assert evidence['forbidden_traversals'] == 0
        assert evidence['source_camera_evidence']['coverage'] == 'UNVERIFIED'
        assert route['routing_context']['policy_version'] == country.manifest['policy_version']
        requirements = route['avoidance_assessment']['requirements']
        assert next(r for r in requirements if r['category'] == 'speed_cameras')['status'] == 'UNVERIFIED'
        assert route['navigation_allowed'] is False


@pytest.mark.parametrize('mutation', [
    lambda b: b.update(start='0,0.001'),
    lambda b: b.update(via_points=[{'lat': 0, 'lon': .01}]),
    lambda b: b.update(avoid_unpaved=True),
    lambda b: b['avoidance_requirements'][0].update(enabled=False),
])
def test_changed_or_unsupported_request_refuses_before_execution(country, monkeypatch, mutation):
    execute = Mock(side_effect=AssertionError('unsupported request must not execute'))
    monkeypatch.setattr(country._native, '_execute', execute)
    request = body(); mutation(request)
    identities = {key: country.manifest[key] for key in ('graph_version', 'source_version', 'policy_version')}
    with pytest.raises((Refused, PolicyRefused, ValueError)):
        country.app_bridge().calculate('country_east', request, identities)
    execute.assert_not_called()


def test_stale_identity_refuses_before_execution(country, monkeypatch):
    execute = Mock(side_effect=AssertionError('stale request'))
    monkeypatch.setattr(country._native, '_execute', execute)
    identities = {key: country.manifest[key] for key in ('graph_version', 'source_version', 'policy_version')}
    identities['graph_version'] = 'f'*64
    with pytest.raises(Refused, match='version_changed'):
        country.app_bridge().calculate('country_east', body(), identities)
    execute.assert_not_called()


def test_cache_and_missing_camera_rule_cannot_supply_permission(country):
    selected = country.app_bridge().preflight('country_east', body(), {
        key: country.manifest[key] for key in ('graph_version', 'source_version', 'policy_version')
    })['policy_report']['selected']
    with pytest.raises(Refused, match='cache_not_enabled'):
        country.route('country_east', selected, evidence_cache={}, cache_key='cached')
    with pytest.raises(Refused, match='camera_rule_required'):
        country.policy('country_east', {'profile': 'car', 'requirements': []})


@pytest.mark.parametrize('fault', ['metrics', 'forbidden_key', 'query_graph'])
def test_existing_validator_rejects_corrupted_native_candidate(country, accepted, fault):
    _, reports, _ = accepted
    report = copy.deepcopy(reports[-1]); row = report['cases'][0]['candidates'][-1]
    if fault == 'metrics': row['distance_km'] = -1
    elif fault == 'forbidden_key': row['edge_intervals'][0][2] = report['cases'][0]['blocked_edge_keys'][0]
    else: row['query_graph_intervals'] = []
    with pytest.raises(Refused):
        country._native.validate(report, country.cases['country_east'])


def test_swapped_native_association_cannot_replace_current_source_proof(country, accepted):
    _, reports, _ = accepted
    report = copy.deepcopy(reports[-1])
    report['associations'][0]['candidates'][0]['directed_edge_keys'] = [999]
    with pytest.raises(Refused, match='association_evidence'):
        country._check_associations(report, country._proof)


def test_mutated_proof_or_registry_cannot_reuse_context(country, monkeypatch):
    changed = copy.deepcopy(country._proof)
    changed['observations'].clear()
    monkeypatch.setattr(country, '_proof', changed)
    with pytest.raises(Refused, match='context_changed'):
        country.verify()


def test_saved_reference_restores_with_fresh_execution_and_full_settings(country, accepted, monkeypatch):
    reference = accepted[2]['plan_reference']
    execute = Mock(wraps=country._native._execute)
    scan = Mock(wraps=country._scan)
    monkeypatch.setattr(country._native, '_execute', execute)
    monkeypatch.setattr(country, '_scan', scan)
    result = country.app_bridge().restore(copy.deepcopy(reference))
    assert result['plan_reference'] == reference
    assert result['app_request_context']['app_request'] == body()
    assert execute.call_count == 2 and scan.call_count == 1
    assert result['navigation_allowed'] is False


@pytest.mark.parametrize('field', ['graph_version', 'source_version', 'policy_version'])
def test_saved_version_mismatch_refuses_before_execution(country, accepted, monkeypatch, field):
    reference = copy.deepcopy(accepted[2]['plan_reference'])
    reference[field] = 'f'*64
    execute = Mock(side_effect=AssertionError('stale reference must not execute'))
    monkeypatch.setattr(country._native, '_execute', execute)
    with pytest.raises(Refused, match='version_changed'):
        country.app_bridge().restore(reference)
    execute.assert_not_called()


def test_baseline_already_avoiding_camera_cannot_satisfy_exclusion_check(country, accepted, monkeypatch):
    _, reports, result = accepted
    bypass = copy.deepcopy(reports[-1])
    case = bypass['cases'][0]
    case.update(alternatives=False, blocked_edge_keys=[], candidates=case['candidates'][:1])
    execute = Mock(return_value=bypass)
    monkeypatch.setattr(country, '_scan', lambda: copy.deepcopy(country._proof))
    monkeypatch.setattr(country, '_execute_case', execute)
    with pytest.raises(Refused, match='baseline_does_not_exercise'):
        country.route('country_east', result['policy_report']['selected'])
    assert execute.call_count == 1


@pytest.mark.parametrize('mutation', [
    lambda r: r.update(unknown=True),
    lambda r: r['cases'][0].update(no_speed_cameras=True),
    lambda r: r['cases'][0].update(blocked_associations=[]),
    lambda r: r['cases'][0].update(points=[[0, 0], [float('nan'), 0]]),
    lambda r: r['associations'][0].update(expected_osm_way_ids=[True]),
    lambda r: r['country_camera_relations'].update(east_camera=True),
])
def test_invalid_operator_registry_refuses_before_native_context(tmp_path, mutation):
    value = registry(); mutation(value)
    path = tmp_path / 'registry.json'; path.write_text(json.dumps(value))
    manifest = dict(source_version='a'*64, graph_version='b'*64,
                    hashes=dict(config='c'*64), paths=dict(registry=str(path)))
    with pytest.raises(Refused):
        RegisteredCountryCameraBridge(manifest, isolated=True, expected=dict(
            source_sha256='a'*64, config_sha256='c'*64, graph_version='b'*64))


def test_duplicate_registry_keys_refuse_before_context(tmp_path):
    path = tmp_path / 'registry.json'; path.write_text('{"cases":[],"cases":[]}')
    manifest = dict(source_version='a'*64, graph_version='b'*64,
                    hashes=dict(config='c'*64), paths=dict(registry=str(path)))
    with pytest.raises(Refused, match='duplicate_key'):
        RegisteredCountryCameraBridge(manifest, isolated=True, expected=dict(
            source_sha256='a'*64, config_sha256='c'*64, graph_version='b'*64))


def test_legacy_combined_camera_policy_is_not_narrowed_to_speed(country, monkeypatch):
    request = body()
    request.update(enable_hazard_avoidance=True, avoid_cameras=True)
    execute = Mock(side_effect=AssertionError('combined mandatory cameras unsupported'))
    monkeypatch.setattr(country._native, '_execute', execute)
    versions = {key: country.manifest[key] for key in ('graph_version', 'source_version', 'policy_version')}
    with pytest.raises(PolicyRefused) as caught:
        country.app_bridge().calculate('country_east', request, versions)
    categories = {row['category'] for row in caught.value.report['unresolved_mandatory']}
    assert {'red_light_cameras', 'other_cameras'} <= categories
    execute.assert_not_called()


def test_oversized_registry_refuses_before_context(tmp_path):
    path = tmp_path / 'registry.json'; path.write_bytes(b' ' * 65537)
    manifest = dict(source_version='a'*64, graph_version='b'*64,
                    hashes=dict(config='c'*64), paths=dict(registry=str(path)))
    with pytest.raises(Refused, match='file_limit'):
        RegisteredCountryCameraBridge(manifest, isolated=True, expected=dict(
            source_sha256='a'*64, config_sha256='c'*64, graph_version='b'*64))


def test_native_collection_does_not_initialize_production_services():
    script = """
import importlib.abc
import sys
class NoProductionImports(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in ('dotenv', 'requests', 'voyagr.services', 'voyagr.config'):
            raise ImportError('Production dependency imported: ' + fullname)
sys.meta_path.insert(0, NoProductionImports())
sys.path.insert(0, sys.argv[1])
sys.path.insert(0, sys.argv[2])
import test_gh11_country_camera_bridge
assert callable(test_gh11_country_camera_bridge.install_registered_preview)
"""
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run([sys.executable, '-I', '-c', script, str(root), str(root / 'tests')],
                            capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr
