"""Offline regressions for the real decorated handler's preview boundary."""
import copy
from unittest.mock import Mock
import pytest
from voyagr.services.routing.gh11_preview import FLAG, EXTENSION


@pytest.fixture
def web(monkeypatch):
    import voyagr_web
    monkeypatch.setitem(voyagr_web.app.config, FLAG, False)
    monkeypatch.delitem(voyagr_web.app.extensions, EXTENSION, raising=False)
    # Isolate limiter state from other tests, retaining the actual decorator.
    monkeypatch.setattr(voyagr_web.route_limiter, 'is_allowed', Mock(return_value=True))
    return voyagr_web


def post(web, **kwargs):
    return web.app.test_client().post('/api/route', json={}, **kwargs)


def test_default_off_ignores_preview_extension_and_client_activation(web, monkeypatch):
    adapter = Mock(side_effect=AssertionError('Preview must remain disabled'))
    monkeypatch.setitem(web.app.extensions, EXTENSION, adapter)
    response = post(web, headers={'X-GH11-Isolated-Preview': 'true', 'X-GH11-UK-Test':'synthetic-only'})
    assert response.status_code == 400
    adapter.assert_not_called()
    assert response.headers['Cache-Control'] == 'private, no-store'


@pytest.mark.parametrize('flag', [True, 'true', 1, None])
def test_missing_or_invalid_enabled_adapter_refuses_before_legacy(web, monkeypatch, flag):
    monkeypatch.setitem(web.app.config, FLAG, flag)
    legacy = Mock(side_effect=AssertionError('Legacy routing forbidden'))
    monkeypatch.setattr(web, 'resolve_fuel_pricing', legacy)
    response = post(web)
    assert response.status_code == 503
    assert response.get_json()['navigation_allowed'] is False
    assert response.headers['Cache-Control'] == 'private, no-store'
    assert 'Cookie' in response.vary
    legacy.assert_not_called()


def test_rate_limit_still_precedes_enabled_adapter(web, monkeypatch):
    adapter = Mock(side_effect=AssertionError('Rate limited request must not route'))
    monkeypatch.setitem(web.app.config, FLAG, True)
    monkeypatch.setitem(web.app.extensions, EXTENSION, adapter)
    web.route_limiter.is_allowed.return_value = False
    assert post(web).status_code == 429
    adapter.assert_not_called()


def test_adapter_exception_refuses_without_exposing_private_details(web, monkeypatch):
    monkeypatch.setitem(web.app.config, FLAG, True)
    monkeypatch.setitem(web.app.extensions, EXTENSION, Mock(side_effect=RuntimeError('SECRET coordinate token path')))
    response = post(web)
    assert response.status_code == 422
    assert 'SECRET' not in response.get_data(as_text=True)
    assert response.get_json()['automatic_selection_allowed'] is False


def test_install_requires_explicit_isolation_and_actual_bridge(web):
    from voyagr.services.routing.gh11_preview import install_registered_preview
    with pytest.raises(ValueError, match='isolated_registered_bridge_required'):
        install_registered_preview(web.app, Mock(), isolated=True, case_id='client_case')
    assert web.app.config[FLAG] is False


def registered_fixture(web, monkeypatch):
    from types import SimpleNamespace
    from prototypes.graphhopper11.app_request_bridge import RegisteredAppRequestBridge
    from voyagr.services.routing.gh11_preview import install_registered_preview
    versions = {key: 'a'*64 for key in ('graph_version', 'source_version', 'policy_version')}
    bridge = object.__new__(RegisteredAppRequestBridge)
    bridge.bridge = SimpleNamespace(manifest=versions, cases={'operator_case': {}})
    bridge.private_cache = None
    result = {'request_binding': 'b'*64, 'app_preview': {
        'success': True, 'navigation_allowed': False, 'production_migration': 'NO_GO',
        'routes': [{'navigation_allowed':False, 'automatic_selection_allowed':False,
                    'routing_context':dict(versions, request_binding='b'*64)}]}}
    bridge.calculate = Mock(return_value=result)
    monkeypatch.setitem(web.app.config, FLAG, False)
    monkeypatch.setitem(web.app.extensions, EXTENSION, None)
    install_registered_preview(web.app, bridge, isolated=True, case_id='operator_case')
    return bridge, result


def test_operator_registration_uses_server_case_and_versions_through_real_handler(web, monkeypatch):
    bridge, result = registered_fixture(web, monkeypatch)
    response = post(web, headers={'X-GH11-UK-Case': 'attacker_case'})
    assert response.status_code == 200
    bridge.calculate.assert_called_once_with('operator_case', {}, bridge.bridge.manifest)
    payload = response.get_json()
    assert payload['navigation_allowed'] is False
    assert payload['routes'][0]['automatic_selection_allowed'] is False
    assert payload['routes'][0]['routing_context'] == result['app_preview']['routes'][0]['routing_context']
    assert response.headers['Cache-Control'] == 'private, no-store'


@pytest.mark.parametrize('field', ['navigation_allowed', 'automatic_selection_allowed',
                                  'request_binding', 'graph_version', 'source_version', 'policy_version'])
def test_positive_permission_or_changed_evidence_never_published(web, monkeypatch, field):
    bridge, result = registered_fixture(web, monkeypatch)
    route = result['app_preview']['routes'][0]
    if field in ('navigation_allowed', 'automatic_selection_allowed'):
        route[field] = True
    else:
        route['routing_context'][field] = 'c'*64
    response = post(web)
    assert response.status_code == 422
    assert response.get_json()['navigation_allowed'] is False
    assert 'routes' not in response.get_json()
    bridge.calculate.assert_called_once()


def test_registered_transport_timeout_does_not_try_a_legacy_provider(web, monkeypatch):
    from prototypes.graphhopper11.isolated_app import Refused
    bridge, _ = registered_fixture(web, monkeypatch)
    bridge.calculate.side_effect = Refused('transport_timeout')
    legacy = Mock(side_effect=AssertionError('No fallback'))
    monkeypatch.setattr(web, 'resolve_fuel_pricing', legacy)
    assert post(web).status_code == 504
    legacy.assert_not_called()


def test_nested_private_scope_never_issues_legacy_cookie(web, monkeypatch):
    from flask import g
    from prototypes.graphhopper11.private_complete_cache import PrivateCompleteCache
    from voyagr.services.routing.gh11_preview import install_registered_preview
    bridge, result = registered_fixture(web, monkeypatch)
    bridge.private_cache = PrivateCompleteCache(start_sweeper=False)
    def calculate(*args):
        g.private_route_cache_written = True
        return result
    bridge.calculate.side_effect = calculate
    install_registered_preview(web.app, bridge, isolated=True, case_id='operator_case')
    response = post(web, base_url='https://localhost')
    cookies = response.headers.getlist('Set-Cookie')
    assert response.status_code == 200
    assert any(cookie.startswith('__Host-voyagr-gh11-scope=') for cookie in cookies)
    assert not any(cookie.startswith('__Host-voyagr-route-scope=') for cookie in cookies)
    assert all('Secure' in cookie and 'HttpOnly' in cookie and 'SameSite=Strict' in cookie for cookie in cookies)


def test_legacy_assessor_cannot_replace_registered_negative_permissions(web, monkeypatch):
    from voyagr.services.routing import integrity_api
    bridge, _ = registered_fixture(web, monkeypatch)
    assess = Mock(side_effect=AssertionError('Legacy assessor must not rewrite registered evidence'))
    monkeypatch.setattr(integrity_api, 'assess_response', assess)
    response = post(web)
    assert response.status_code == 200
    assert response.get_json()['navigation_allowed'] is False
    assert response.get_json()['automatic_selection_allowed'] is False
    assess.assert_not_called()


@pytest.mark.parametrize('status', [401, 403])
def test_existing_access_guard_can_refuse_before_preview(web, monkeypatch, status):
    from flask import jsonify
    bridge, _ = registered_fixture(web, monkeypatch)
    existing = web.app.before_request_funcs.get(None, [])
    monkeypatch.setitem(web.app.before_request_funcs, None,
                        [lambda: (jsonify(success=False), status)] + existing)
    assert post(web).status_code == status
    bridge.calculate.assert_not_called()


def test_fuel_response_wrapper_retains_preview_restrictions(web, monkeypatch):
    from flask import g
    from voyagr.services.route_fuel_pricing import resolve_fuel_pricing
    bridge, result = registered_fixture(web, monkeypatch)
    _, metadata, _ = resolve_fuel_pricing({'fuel_price': 1.23})
    def calculate(*args):
        g.route_fuel_pricing = metadata
        g.route_cost_request = {'fuel_price': 1.23}
        return result
    bridge.calculate.side_effect = calculate
    response = post(web)
    assert response.status_code == 200
    payload = response.get_json()
    assert payload['fuel_pricing']['source'] == 'MANUAL'
    assert payload['routes'][0]['fuel_pricing']['source'] == 'MANUAL'
    assert payload['navigation_allowed'] is False
    assert payload['routes'][0]['automatic_selection_allowed'] is False


# Native handler acceptance uses the same complete observed synthetic region.
from test_gh11_regional_preview import observed, region, body as regional_body  # noqa: F401


def test_full_uk_handler_regional_calculate_and_fresh_saved_request(region, web, monkeypatch):
    from voyagr.services.routing.gh11_preview import install_regional_preview
    from voyagr.services.routing import integrity_api
    legacy = Mock(side_effect=AssertionError('Regional request must not use legacy routing or hazard assessment'))
    monkeypatch.setattr(web, 'resolve_fuel_pricing', legacy)
    monkeypatch.setattr(integrity_api, 'assess_response', legacy)
    install_regional_preview(web.app, region, isolated=True)
    client = web.app.test_client()
    selected = regional_body()
    calculate = region.calculate
    calls = []
    def counted(request, versions):
        calls.append(copy.deepcopy(request))
        return calculate(request, versions)
    monkeypatch.setattr(region, 'calculate', counted)
    for raw in ['{"start":"0,0","start":"1,1"}',
                '{"settings":{"rule":1,"rule":2}}',
                '{"padding":"' + 'x' * 4096 + '"}']:
        response = client.post('/api/route', data=raw, content_type='application/json')
        assert response.status_code == 422
        assert 'routes' not in response.get_json()
    assert calls == []
    first = client.post('/api/route', json=selected)
    assert first.status_code == 200
    payload = first.get_json()
    assert payload['region_scope'] == region.scope()
    for route in payload['routes']:
        assert route['navigation_allowed'] is False
        assert route['automatic_selection_allowed'] is False
        assert route['routing_context']['policy_version'] == region.versions['policy_version']
        assert route['routing_context']['region_scope'] == region.scope()
        assert route['routing_context']['scope'] == 'PINNED_OSM_SNAPSHOT_RECORDS_ONLY'
        assert route['gh11_evidence']['forbidden_traversals'] == 0
    # A restored selected request traverses Calculate freshly, never legacy cache.
    restored = client.post('/api/route', json=copy.deepcopy(selected))
    assert restored.status_code == 200
    assert restored.get_json()['routes'][0]['id'] == payload['routes'][0]['id']
    assert calls == [selected, selected]
    assert not any('__Host-voyagr-route-scope=' in cookie for cookie in restored.headers.getlist('Set-Cookie'))
    changed = regional_body(end='0,0')
    different = client.post('/api/route', json=changed)
    assert different.status_code == 200
    assert different.get_json()['routes'][0]['id'] != payload['routes'][0]['id']
    for refused in [regional_body(start='1,1'), dict(selected, avoid_unpaved=True)]:
        response = client.post('/api/route', json=refused)
        assert response.status_code == 422
        assert 'routes' not in response.get_json()
    region._clock = lambda: 200
    assert client.post('/api/route', json=selected).status_code == 422
    legacy.assert_not_called()


def test_regional_installation_cannot_be_requested_by_client(web):
    from voyagr.services.routing.gh11_preview import install_regional_preview, FLAG
    for isolated, context in [(False, None), (True, Mock())]:
        with pytest.raises(ValueError, match='isolated_regional_context_required'):
            install_regional_preview(web.app, context, isolated=isolated)
    assert web.app.config[FLAG] is False
