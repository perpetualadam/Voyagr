"""Explicit operator-installed, default-off isolated previews. No engine fallback.

Installation belongs only in an isolated application factory. No environment
variable, request header or request body can install or enable this adapter.
"""
import json

from flask import current_app, g, jsonify, request

FLAG = 'GH11_ISOLATED_PREVIEW'
EXTENSION = 'gh11_registered_preview'


def install_registered_preview(app, bridge, *, isolated=False, case_id=None, case_selector=None):
    from prototypes.graphhopper11.app_request_bridge import RegisteredAppRequestBridge
    if isolated is not True or not isinstance(bridge, RegisteredAppRequestBridge):
        raise ValueError('isolated_registered_bridge_required')
    if (case_id is None) == (case_selector is None):
        raise ValueError('one_operator_case_selector_required')
    if case_selector is not None and not callable(case_selector):
        raise ValueError('operator_case_selector_required')
    if case_id is not None and case_id not in bridge.bridge.cases:
        raise ValueError('registered_case_required')

    def calculate():
        selected = case_selector() if case_selector is not None else case_id
        versions = {key: bridge.bridge.manifest[key]
                    for key in ('graph_version', 'source_version', 'policy_version')}
        result = bridge.calculate(selected, getattr(g, 'gh11_preview_body', request.get_json(silent=True)), versions)
        return _publish_preview(result, versions)

    # Separate signing secret and cookie namespace; retain the outer real route
    # session decorator too. Neither cache shares evidence with legacy engines.
    protected = (bridge.private_cache.module.private_route_session(calculate)
                 if bridge.private_cache is not None else calculate)

    def scoped_calculate():
        # The nested GH11 capability must never be emitted under the outer UK
        # cookie name, nor mark the legacy cache as written.
        fields = ('private_route_scope', 'private_route_key', 'private_route_cache_written')
        previous = {field: getattr(g, field, None) for field in fields}
        try:
            return protected()
        finally:
            for field, value in previous.items():
                setattr(g, field, value)

    app.extensions[EXTENSION] = scoped_calculate
    app.config[FLAG] = True


def _publish_preview(result, versions):
    payload = result['app_preview']
    routes = payload.get('routes')
    if (payload.get('success') is not True or payload.get('navigation_allowed') is not False
            or payload.get('production_migration') != 'NO_GO'
            or payload.get('automatic_selection_allowed', False) is not False
            or not isinstance(routes, list) or not 1 <= len(routes) <= 3
            or any(row.get('navigation_allowed') is not False
                   or row.get('automatic_selection_allowed') is not False
                   or row.get('routing_context', {}).get('request_binding') != result['request_binding']
                   or any(row.get('routing_context', {}).get(key) != versions[key] for key in versions)
                   for row in routes)):
        raise ValueError('invalid_preview_envelope')
    payload['automatic_selection_allowed'] = False
    g.gh11_registered_preview = True
    return jsonify(payload)


def install_regional_preview(app, region, *, isolated=False):
    """Connect a trusted observed region to an isolated UK handler; no fallback.

    Installation is a Python factory action only. Client flags cannot activate it.
    Every Calculate, including a saved request, executes and validates freshly.
    """
    from prototypes.graphhopper11.regional_preview import RegionalSnapshotPreview
    if isolated is not True or type(region) is not RegionalSnapshotPreview:
        raise ValueError('isolated_regional_context_required')
    region.verify()

    def calculate():
        # The legacy request parser permits duplicate keys. Regional execution
        # keeps its stricter JSON contract and finite body budget.
        if not request.is_json or (request.content_length or 0) > 4096:
            raise ValueError('regional_json_contract')
        raw = request.get_data()
        if len(raw) > 4096:
            raise ValueError('regional_json_contract')
        def unique(pairs):
            row = {}
            for key, value in pairs:
                if key in row:
                    raise ValueError('regional_json_contract')
                row[key] = value
            return row
        body = json.loads(raw, object_pairs_hook=unique)
        versions = dict(region.versions)
        result = region.calculate(body, versions)
        region.verify()
        if versions != region.versions:
            raise ValueError('regional_context_changed')
        return _publish_preview(result, versions)

    # No legacy or registered capability cache: regional Calculate always runs
    # fresh and retains the ordinary handler's authentication/rate/session guards.
    app.extensions[EXTENSION] = calculate
    app.config[FLAG] = True


def maybe_registered_preview():
    enabled = current_app.config.get(FLAG, False)
    if enabled is False:
        return None
    try:
        adapter = current_app.extensions.get(EXTENSION)
        if enabled is not True or not callable(adapter):
            return _refusal(503)
        return adapter()
    except Exception as error:
        # No raw provider errors, paths, coordinates or credentials in responses.
        from prototypes.graphhopper11.isolated_app import Refused
        return _refusal(504 if isinstance(error, Refused) and str(error) == 'transport_timeout' else 422)


def _refusal(status):
    return jsonify(success=False, error='Isolated registered request refused',
                   navigation_allowed=False, automatic_selection_allowed=False), status
