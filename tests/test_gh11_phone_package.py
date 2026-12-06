"""Default-off isolated phone boundary and clean package tests, no real data."""
import base64
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from flask import Flask
import pytest

from prototypes.graphhopper11.container.phone.app import install_guard, read_json, read_password, verify_package
from prototypes.graphhopper11.container.phone.package import selected


@pytest.fixture
def client():
    app = Flask(__name__)
    region = SimpleNamespace(verify=Mock(), versions={'policy_version':'a'*64}, scope=lambda: {'navigation_allowed':False})
    app.add_url_rule('/', endpoint='index', view_func=lambda: '<html><body>UK page</body></html>')
    app.add_url_rule('/api/route', endpoint='route', view_func=lambda: {'success':True}, methods=['POST'])
    app.add_url_rule('/api/me', endpoint='account', view_func=lambda: pytest.fail('Blocked API executed'))
    @app.after_request
    def permissive(response):
        response.headers['Access-Control-Allow-Origin']='*'
        response.headers['Cache-Control']='public'
        return response
    install_guard(app, region, 'a'*64)
    return app.test_client()


def auth(**extra):
    return {'Authorization':'Basic '+base64.b64encode(('prototype:'+'a'*64).encode()).decode(), **extra}


@pytest.mark.parametrize('path',['/','/api/route','/static/gh11-regional-setup.js','/static/example.js','/api/prototype/regional/context'])
def test_every_surface_requires_authentication(client,path):
    assert client.get(path).status_code==401


def test_allowlist_csrf_and_final_headers(client):
    response=client.get('/',headers=auth())
    assert response.status_code==200
    assert 'regionalUseSupportedSettings' in response.get_data(as_text=True)
    assert client.get('/static/gh11-regional-setup.js',headers=auth()).status_code==200
    assert response.headers['Cache-Control']=='private, no-store'
    assert 'Access-Control-Allow-Origin' not in response.headers
    assert "connect-src 'self'" in response.headers['Content-Security-Policy']
    assert client.get('/api/me',headers=auth()).status_code==404
    assert client.get('/__lab__/evidence',headers=auth()).status_code==404
    assert client.get('/service-worker.js',headers=auth()).status_code==404
    assert client.get('/',headers=auth(Host='external.example')).status_code==403
    assert client.post('/api/route',json={},headers=auth(Origin='https://external.example')).status_code==403
    assert client.post('/api/route',json={},headers=auth(**{'Sec-Fetch-Site':'cross-site'})).status_code==403
    assert client.post('/api/route',json={},headers=auth()).status_code==200
    assert client.post('/api/route',data='x'*4097,headers=auth()).status_code==413
    assert client.get('/map/styles/liberty/style.json',headers=auth()).get_json()['sources']=={}


def test_private_secret_and_duplicate_json(tmp_path):
    secret=tmp_path/'secret';secret.write_text('a'*64);secret.chmod(0o400)
    assert read_password(secret)=='a'*64
    secret.chmod(0o600)
    with pytest.raises(ValueError,match='permissions'):read_password(secret)
    config=tmp_path/'region.json';config.write_text('{"a":1,"a":2}')
    with pytest.raises(ValueError,match='json_contract'):read_json(config)


def test_package_identity_and_escaping_paths(tmp_path):
    code=tmp_path/'app.py';code.write_text('print(1)')
    (tmp_path/'package.json').write_text(json.dumps({'app.py':hashlib.sha256(code.read_bytes()).hexdigest()}))
    verify_package(tmp_path)
    code.write_text('print(2)')
    with pytest.raises(ValueError,match='changed'):verify_package(tmp_path)
    (tmp_path/'package.json').write_text(json.dumps({'../outside.py':'a'*64}))
    with pytest.raises(ValueError,match='changed'):verify_package(tmp_path)


@pytest.mark.parametrize('name',['.env','voyagr_web.db','owner.json','.git/config','static/secret.env','inputs/source.osm.pbf','prototypes/graphhopper11/uk_calculate_test_server.py','prototypes/graphhopper11/container/phone/browser.py','prototypes/graphhopper11/container/phone/smoke.py'])
def test_context_excludes_credentials_runtime_and_map_inputs(name):
    assert not selected(name)


def test_incorrect_basic_password_refuses(client):
    wrong='Basic '+base64.b64encode(b'prototype:wrong').decode()
    assert client.get('/',headers={'Authorization':wrong}).status_code==401


def test_context_never_returns_stale_scope():
    app=Flask(__name__)
    region=SimpleNamespace(verify=Mock(side_effect=RuntimeError('private detail')), versions={},scope=Mock())
    install_guard(app,region,'a'*64)
    response=app.test_client().get('/api/prototype/regional/context',headers=auth())
    assert response.status_code==422
    assert 'private detail' not in response.get_data(as_text=True)
    region.scope.assert_not_called()


def test_check_tools_cannot_select_a_remote_docker_context(monkeypatch):
    from prototypes.graphhopper11.container.phone import local_docker
    monkeypatch.setenv('DOCKER_HOST','ssh://remote')
    monkeypatch.setenv('DOCKER_CONTEXT','remote')
    monkeypatch.setenv('DOCKER_CONFIG','/private/registry-config')
    invoke=Mock(return_value=SimpleNamespace(returncode=0,stdout='local',stderr=''))
    monkeypatch.setattr(local_docker.subprocess,'run',invoke)
    assert local_docker.docker(['version'])=='local'
    args,kwargs=invoke.call_args
    assert args[0][:2]==['docker','--host=unix:///var/run/docker.sock']
    assert 'DOCKER_HOST' not in kwargs['env'] and 'DOCKER_CONTEXT' not in kwargs['env']
    assert kwargs['env']['DOCKER_CONFIG']=='/private/registry-config'
