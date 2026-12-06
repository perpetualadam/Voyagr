"""Operator-only full UK regional preview. No listener, production or test hooks."""
import hmac
import importlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from urllib.parse import urlsplit

from flask import jsonify, request

from prototypes.graphhopper11.isolated_app import LocalJavaBridge, digest
from prototypes.graphhopper11.regional_preview import RegionalSnapshotPreview


def read_json(path):
    def unique(pairs):
        row = {}
        for key, value in pairs:
            if key in row:
                raise ValueError('phone_json_contract')
            row[key] = value
        return row
    raw = Path(path).read_bytes()
    if len(raw) > 1024 * 1024:
        raise ValueError('phone_json_budget')
    return json.loads(raw, object_pairs_hook=unique)


def read_password(path):
    path = Path(path)
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o400):
        raise ValueError('phone_secret_permissions')
    password = path.read_text().strip()
    if re.fullmatch('[0-9a-f]{64}', password) is None:
        raise ValueError('phone_secret_format')
    return password


def verify_package(root):
    root = Path(root).resolve()
    rows = read_json(root / 'package.json')
    if not isinstance(rows, dict) or not rows:
        raise ValueError('phone_package_contract')
    for name, expected in rows.items():
        path = root / name
        if (not isinstance(name, str) or path.is_symlink() or
                not path.resolve().is_relative_to(root) or
                not re.fullmatch('[0-9a-f]{64}', expected) or digest(path) != expected):
            raise ValueError('phone_package_changed')


def install_guard(app, region, password):
    """Authenticate/allow-list before all existing application request hooks."""
    def guard():
        auth = request.authorization
        if (not auth or auth.type.lower() != 'basic' or auth.username != 'prototype'
                or not hmac.compare_digest((auth.password or '').encode(), password.encode())):
            return jsonify(success=False, error='Authentication required'), 401, {'WWW-Authenticate': 'Basic realm="Regional UK preview"'}
        if urlsplit(request.host_url).hostname not in {'localhost', '127.0.0.1', '::1'}:
            return jsonify(success=False, error='Local access required'), 403
        if (request.headers.get('Sec-Fetch-Site') == 'cross-site' or
                request.headers.get('Origin') not in (None, request.host_url.rstrip('/'))):
            return jsonify(success=False, error='Cross-origin request refused'), 403
        path = request.path
        read = request.method in {'GET', 'HEAD'}
        allowed = (read and (path in {'/', '/api/config', '/api/prototype/regional/context'}
                   or path.startswith(('/static/', '/_voyagr/assets/', '/map/styles/'))))
        if not (allowed or request.method == 'POST' and path == '/api/route'):
            return jsonify(success=False, error='Unavailable in isolated regional preview', navigation_allowed=False), 404
        if request.method == 'POST' and (not request.is_json or (request.content_length or 0) > 4096):
            return jsonify(success=False, error='Regional JSON request refused', navigation_allowed=False), 413
        if read and path.startswith('/static/map/styles/') and path.endswith('/style.json'):
            return jsonify(version=8, name='Regional route inspection — no basemap', sources={}, layers=[])
        return None
    app.before_request_funcs.setdefault(None, []).insert(0, guard)
    app.config['MAX_CONTENT_LENGTH'] = 4096

    @app.get('/static/gh11-regional-setup.js')
    def setup_script():
        return app.response_class(Path(__file__).with_name('setup.js').read_bytes(),
                                  mimetype='application/javascript')

    @app.get('/api/prototype/regional/context')
    def context():
        try:
            region.verify()
            return jsonify(success=True, versions=region.versions, region_scope=region.scope(), navigation_allowed=False)
        except Exception:
            return jsonify(success=False, error='Regional evidence unavailable', navigation_allowed=False), 422

    @app.get('/map/styles/<path:style>')
    def map_style(style):
        # Deliberately no remote tiles or fabricated road/legal/camera layers.
        return jsonify(version=8, name='Regional route inspection — no basemap', sources={}, layers=[])

    @app.after_request
    def private_response(response):
        if request.path == '/' and response.status_code == 200 and response.mimetype == 'text/html':
            banner = ('<aside id="regionalPreviewNotice" style="position:fixed;top:0;left:0;right:0;z-index:10000;background:#182539;color:white;padding:4px;font-size:12px">'
                      '<details><summary>Regional test preview · no basemap · navigation disabled</summary>'
                      '<p>Two-point car previews. Require mapped speed-camera avoidance only; other avoidances off.</p>'
                      '<button type="button" id="regionalUseSupportedSettings">Use supported car settings</button>'
                      '<p id="regionalSetupStatus" role="status" aria-live="polite">Select settings, enter two points, then Calculate. This button does not calculate a route.</p>'
                      '</details></aside><script defer src="/static/gh11-regional-setup.js"></script>')
            response.set_data(response.get_data(as_text=True).replace('<body>', '<body>' + banner, 1))
        response.headers['Cache-Control'] = 'private, no-store'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Vary'] = 'Authorization, Cookie'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval'; "
            "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; "
            "connect-src 'self'; worker-src 'self' blob:; object-src 'none'; "
            "base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        for key in list(response.headers.keys()):
            if key.lower().startswith('access-control-'):
                response.headers.pop(key, None)
        return response

    # Flask runs after-request callbacks in reverse registration order. Finish
    # after the normal app/CORS callbacks so none can relax these headers.
    callbacks = app.after_request_funcs[None]
    callbacks.insert(0, callbacks.pop())


def load_app():
    """Fixed-path, one-worker package entrypoint; never import on a host checkout."""
    root, inputs, state = Path('/app'), Path('/inputs'), Path('/state')
    if (os.getuid() != 10001 or not state.is_dir() or os.getcwd() != str(state)
            or set(path.name for path in Path('/sys/class/net').iterdir()) != {'lo'}
            or any(not os.statvfs(path).f_flag & os.ST_RDONLY for path in (root, inputs))):
        raise ValueError('phone_container_isolation_required')
    # Server initialization must never write into an operator/production bind.
    mounts = {}
    for line in Path('/proc/self/mountinfo').read_text().splitlines():
        fields = line.split()
        mounts[fields[4]] = (fields[fields.index('-') + 1], set(fields[5].split(',')))
    for directory, limit in (('/state', 64 * 1024**2), ('/tmp', 256 * 1024**2)):
        fs, options = mounts.get(directory, ('', set()))
        volume = os.statvfs(directory)
        if (fs != 'tmpfs' or not {'nosuid', 'nodev'} <= options or
                volume.f_blocks * volume.f_frsize > limit):
            raise ValueError('phone_private_tmpfs_required')
    if 'voyagr_web' in sys.modules:
        raise ValueError('phone_fresh_process_required')
    # Credentials for any production/external service must never enter this app.
    if any(os.environ.get(name) for name in os.environ if any(token in name.upper() for token in
           ('API_KEY', 'ACCESS_KEY', 'SECRET', 'PASSWORD', 'SUPABASE', 'DATABASE_URL', 'REDIS_URL'))):
        raise ValueError('phone_external_credentials_forbidden')
    socket_path = Path('/run/gh11/service.sock')
    info = socket_path.lstat()
    if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid():
        raise ValueError('phone_private_socket_required')
    socket_path.chmod(0o600)
    verify_package(root)
    password = read_password('/run/secrets/gh11-password')
    os.environ.update(PYTHON_DOTENV_DISABLED='1', VOYAGR_PERSONAL_MODE='1',
                      VOYAGR_TRUST_PROXY='0', VOYAGR_ASSET_RELEASE_DIR='/state/assets')
    import requests
    def offline(*_args, **_kwargs):
        raise RuntimeError('phone_outbound_http_disabled')
    requests.sessions.Session.send = offline
    manifest = read_json(inputs / 'manifest.json')
    if any(Path(manifest['paths'][name]).is_symlink() or not Path(manifest['paths'][name]).resolve().is_relative_to(inputs)
           for name in ('jar', 'graph', 'config', 'source', 'registry')):
        raise ValueError('phone_input_path')
    native = LocalJavaBridge(manifest, timeout=60, heap_mb=512)
    seed = next((case['id'] for case in native.registry['cases'] if case.get('observe_source') is True), None)
    if seed is None:
        raise ValueError('phone_observed_seed_required')
    native.route(seed, force_refresh=True)
    config = read_json(inputs / 'region.json')
    required = {'bounds', 'observed_at_epoch', 'valid_until_epoch'}
    optional = {'route_bounds', 'export_receipt', 'export_receipt_sha256'}
    if not isinstance(config, dict) or not required <= set(config) or set(config) - required - optional:
        raise ValueError('phone_region_contract')
    if 'export_receipt' in config:
        receipt = Path(config['export_receipt'])
        if receipt.is_symlink() or not receipt.resolve().is_relative_to(inputs):
            raise ValueError('phone_receipt_path')
    region = RegionalSnapshotPreview(native, isolated=True, **config)
    web = importlib.import_module('voyagr_web')
    app = web.app
    app.instance_path = '/state/instance'
    app.secret_key = os.urandom(32)
    install_guard(app, region, password)
    # Keep the pure boundary helpers independent of full-web dependencies.
    from voyagr.services.routing.gh11_preview import install_regional_preview
    install_regional_preview(app, region, isolated=True)
    app.extensions['gh11_phone_region'] = region
    return app
