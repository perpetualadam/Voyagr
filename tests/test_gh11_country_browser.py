"""Authenticated isolated viewer on the real country bridge; no production boot."""
import base64
import json
import os
from pathlib import Path
import signal
import subprocess
import threading
from unittest.mock import Mock

import pytest
from werkzeug.serving import make_server, WSGIRequestHandler

from prototypes.graphhopper11.isolated_app import create_app
from test_gh11_country_camera_bridge import country, native_camera  # noqa: F401

PASSWORD = 'f' * 64
AUTH = {'Authorization': 'Basic ' + base64.b64encode(('prototype:' + PASSWORD).encode()).decode()}


@pytest.mark.parametrize('options', [dict(country_expected={}), dict(isolated_country=True),
                                     dict(country_expected={}, isolated_country=1)])
def test_country_viewer_requires_explicit_factory_before_inputs(options):
    with pytest.raises(ValueError, match='explicit_isolated_country_factory_required'):
        create_app({}, password=PASSWORD, **options)


@pytest.fixture(scope='module')
def country_app(country):
    return create_app(country._native.manifest, password=PASSWORD,
                      country_expected=country.expected, isolated_country=True)


def test_country_factory_auth_origin_legacy_and_cache_boundaries(country_app, monkeypatch):
    bridge = country_app.extensions['gh11_bridge']
    execute = Mock(side_effect=AssertionError('guard refusal must not execute Java'))
    monkeypatch.setattr(bridge._native, '_execute', execute)
    client = country_app.test_client()
    assert client.get('/').status_code == 401
    response = client.get('/api/prototype/cases', headers=AUTH)
    assert response.status_code == 200
    assert 'no-store' in response.headers['Cache-Control']
    assert response.get_json()['viewer_request_budget_ms'] == 90000
    row = response.get_json()['case_requests']['country_east']
    assert row['avoidance_requirements'] == [dict(category='speed_cameras', enabled=True, mode='mandatory')]
    for endpoint in ('route', 'policy', 'restore'):
        result = client.post('/api/prototype/' + endpoint, json={}, headers=AUTH)
        assert result.status_code == 422
        assert result.get_json()['reason'] == 'complete_country_request_required'
    cross = client.post('/api/prototype/app-route', json={}, headers={**AUTH, 'Origin': 'https://foreign.invalid'})
    assert cross.status_code == 403
    adapter = country_app.extensions['gh11_app_request_bridge']
    assert adapter.private_cache is None
    execute.assert_not_called()


@pytest.mark.skipif(os.environ.get('GH11_BROWSER_ACCEPTANCE') != '1', reason='Explicit isolated Chromium acceptance not requested')
def test_real_chromium_registered_country_preview_restore_refusal(country_app, monkeypatch):
    bridge = country_app.extensions['gh11_bridge']
    counts = dict(batches=0, scans=0, validations=0)
    for attribute, owner, counter in [('_execute', bridge._native, 'batches'),
                                       ('validate', bridge._native, 'validations'), ('_scan', bridge, 'scans')]:
        original = getattr(owner, attribute)
        def counted(*args, _original=original, _counter=counter, **kwargs):
            counts[_counter] += 1
            return _original(*args, **kwargs)
        monkeypatch.setattr(owner, attribute, counted)
    class Quiet(WSGIRequestHandler):
        def log(self, *_args, **_kwargs):
            pass
    server = make_server('127.0.0.1', 0, country_app, threaded=True, request_handler=Quiet)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    process = None
    try:
        runner = Path(__file__).resolve().parents[1] / 'prototypes/graphhopper11/browser-country-camera-acceptance.cjs'
        process = subprocess.Popen(['node', str(runner), f'http://127.0.0.1:{server.server_port}/'],
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
        try:
            output, errors = process.communicate(timeout=240)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
            pytest.fail('Country browser acceptance exceeded its budget')
        assert process.returncode == 0, errors[-2500:]
        result = json.loads(output)
        assert result['status'] == 'PASS_REGISTERED_COUNTRY_CHROMIUM'
        assert result['external_requests'] == 0 and result['navigation_allowed'] is False
        assert result['synthetic_storage_retained'] and result['phone_acceptance'] == 'UNVERIFIED'
        assert counts == dict(batches=4, scans=2, validations=4)
        bridge.verify(check_source=True)
    finally:
        if process is not None and process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL); process.communicate()
        server.shutdown(); server.server_close(); thread.join(timeout=5)
        assert not thread.is_alive()
