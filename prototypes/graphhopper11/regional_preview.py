"""Dynamic two-point previews on a complete observed small OSM-snapshot graph.

Trusted Python factory only. No HTTP endpoint, country-graph adoption or navigation.
The scope is records in the pinned snapshot, never all physical cameras in a box.
"""
import copy
import json
import math
from pathlib import Path
import tempfile
import threading
import time

from prototypes.graphhopper11.app_request_bridge import normalize_app_request, RegisteredAppRequestBridge
from prototypes.graphhopper11.camera_association import associate_inventory
from prototypes.graphhopper11.policy_compiler import compile_policy
from prototypes.graphhopper11.isolated_app import LocalJavaBridge, Refused, PolicyRefused, app_preview, build_manifest, digest, version

_LOADED_VERSION = digest(__file__)

from prototypes.graphhopper11 import regional_bounds
from prototypes.graphhopper11.regional_bounds import bounds as checked_bounds, contains, export_evidence, validate_candidates

_BOUNDS_LOADED_VERSION = digest(regional_bounds.__file__)

CAMERAS = {'speed_cameras': 'no_speed_cameras', 'red_light_cameras': 'no_red_light_cameras'}


class RegionalSnapshotPreview:
    def __init__(self, native, *, bounds, observed_at_epoch, valid_until_epoch, isolated=False, clock=time.time,
                 route_bounds=None, export_receipt=None, export_receipt_sha256=None):
        if isolated is not True or type(native) is not LocalJavaBridge:
            raise Refused('regional_explicit_observed_factory_required')
        if (not isinstance(bounds, list) or len(bounds) != 4 or
                any(type(v) not in (int, float) or not math.isfinite(v) for v in bounds) or
                not -180 <= bounds[0] < bounds[2] <= 180 or not -90 <= bounds[1] < bounds[3] <= 90):
            raise Refused('regional_bounds_contract')
        if (type(observed_at_epoch) is not int or type(valid_until_epoch) is not int or
                not 0 <= observed_at_epoch < valid_until_epoch <= 253402300799):
            raise Refused('regional_validity_contract')
        if native.surface_context is None or native._surface_observation is None:
            raise Refused('regional_full_observed_inventory_required')
        self._native = native
        self._bounds = checked_bounds(bounds)
        self._route_bounds = checked_bounds(route_bounds) if route_bounds is not None else copy.deepcopy(bounds)
        self._export_path = None
        self._export_digest = export_receipt_sha256
        self._export = None
        if route_bounds is not None:
            self._export_path = Path(export_receipt) if export_receipt is not None else None
            self._export = export_evidence(self._export_path, export_receipt_sha256,
                native.manifest['source_version'], self._bounds, self._route_bounds)
        elif export_receipt is not None or export_receipt_sha256 is not None:
            raise Refused('regional_export_evidence_invalid')
        self._start, self._end, self._clock = observed_at_epoch, valid_until_epoch, clock
        if digest(__file__) != _LOADED_VERSION:
            raise Refused('regional_runtime_changed')
        self._code = _LOADED_VERSION
        if digest(regional_bounds.__file__) != _BOUNDS_LOADED_VERSION:
            raise Refused('regional_runtime_changed')
        self._bounds_code = _BOUNDS_LOADED_VERSION
        self._lock = threading.Lock()
        self._inventory, self._count = copy.deepcopy(native._surface_observation)
        # The existing validator requires *every* native base edge, contiguous
        # edge identities and exact source geometry, under an observed import.
        observed, _, _ = native.surface_context.inventory(self._inventory, self._count)
        if not observed or (self._export is None and any(not self._contains_lonlat(point) for row in observed.values() for point in row['geometry'])):
            raise Refused('regional_search_graph_outside_scope')
        # Check source geometry too: a box around endpoints is not graph coverage.
        for points in native.surface_context.ways.values():
            if self._export is None and any(not self._contains_lonlat([point[0] / 1e7, point[1] / 1e7]) for point in points):
                raise Refused('regional_source_outside_scope')
        self._camera_report = associate_inventory(native, self._inventory, self._count)
        if any(row['status'] != 'MATCHED_EXPLICIT_RELATION_AND_OBSERVED_DIRECTION'
               for row in self._camera_report['observations']):
            raise Refused('regional_camera_association_unresolved')
        self._seed = next((copy.deepcopy(case['points']) for case in native.cases.values()
                           if native.observes_source(case) and len(case['points']) == 2), None)
        if self._seed is None:
            raise Refused('regional_inventory_seed_required')
        self._registry = copy.deepcopy(native.registry)
        self._manifest = copy.deepcopy(native.manifest)
        self._identity = self._memory()
        self.versions = {key: native.manifest[key] for key in ('graph_version', 'source_version')}
        self.versions['policy_version'] = version([native.manifest['policy_version'], self._identity, self._code])
        self._versions_identity = version(self.versions)
        self.verify()

    def _contains_lonlat(self, point):
        west, south, east, north = self._bounds
        return west <= point[0] <= east and south <= point[1] <= north

    def _memory(self):
        return version([self._bounds, self._route_bounds, self._export, self._bounds_code, str(self._export_path), self._export_digest, self._start, self._end, self._inventory, self._count,
                        self._camera_report, self._seed, self._registry, self._manifest,
                        self._native.registry, self._native.cases, self._native.manifest])

    def verify(self):
        self._native.verify(check_source=True)
        self._native.surface_context.verify()
        if self._export is not None:
            if export_evidence(self._export_path, self._export_digest,
                    self._manifest['source_version'], self._bounds, self._route_bounds) != self._export:
                raise Refused('regional_export_evidence_invalid')
        from prototypes.graphhopper11 import regional_bounds
        if digest(regional_bounds.__file__) != self._bounds_code:
            raise Refused('regional_runtime_changed')
        now = self._clock()
        if type(now) not in (int, float) or not math.isfinite(now) or not self._start <= now < self._end:
            raise Refused('regional_source_validity_expired_or_future')
        if (digest(__file__) != self._code or self._memory() != self._identity or
                version(self.versions) != self._versions_identity):
            raise Refused('regional_context_changed')

    def _prepare(self, body, identities):
        self.verify()
        if identities != self.versions:
            raise Refused('version_changed')
        adapted = normalize_app_request(body)
        if adapted['policy_request']['profile'] != 'car':
            raise Refused('regional_car_profile_required')
        if len(adapted['visits']) != 2 or adapted['visits'][0] == adapted['visits'][1]:
            raise Refused('regional_two_distinct_points_required')
        if any(not contains(self._route_bounds, [point[1], point[0]]) for point in adapted['visits']):
            raise Refused('regional_request_outside_scope')
        enabled = [row for row in adapted['policy_request']['requirements'] if row['enabled']]
        if (not enabled or any(row['category'] not in CAMERAS or row['mode'] != 'mandatory' for row in enabled)):
            raise Refused('regional_mandatory_camera_policy_required')
        categories = sorted(row['category'] for row in enabled)
        # Zero-hazard snapshots deliberately remain unsupported until the absence
        # path has independent producer/closure acceptance, not an empty-list guess.
        if any(not any(row['category'] == category for row in self._camera_report['observations']) for category in categories):
            raise Refused('regional_camera_absence_unverified')
        policy = compile_policy(adapted['policy_request'],
            registered_no_speed_cameras='speed_cameras' in categories,
            registered_no_red_light_cameras='red_light_cameras' in categories)
        if not policy['route_preview_allowed']:
            raise PolicyRefused(policy)
        return adapted, categories, policy

    def preflight(self, body, identities):
        adapted, _, policy = self._prepare(body, identities)
        self.verify()
        return dict(success=True, policy_report=policy, region_scope=self.scope(),
                    app_request_context=adapted, **self.versions,
                    navigation_allowed=False, app_integration_allowed=False)

    def calculate(self, body, identities):
        adapted, categories, _ = self._prepare(body, identities)
        if not self._lock.acquire(blocking=False):
            raise Refused('transport_busy')
        try:
            registry = dict(observed_surface_import=copy.deepcopy(self._registry['observed_surface_import']),
                camera_inventory_case='region_inventory', cases=[
                    dict(id='region_inventory', points=self._seed, observe_source=True, max_snap_distance_m=1),
                    dict(id='region_request', points=adapted['visits'], observe_source=True,
                         alternatives=False, max_snap_distance_m=1,
                         **{CAMERAS[category]: True for category in categories})])
            paths = self._manifest['paths']
            # Server-generated registry is per request and never published or
            # written into the original graph/registry. Existing normalizer,
            # policy compiler, native observations and every candidate validator
            # remain in the execution path. No mutation of the shared bridge.
            with tempfile.TemporaryDirectory(prefix='gh11-regional-request-') as scratch:
                path = Path(scratch) / 'registry.json'
                path.write_text(json.dumps(registry))
                manifest = build_manifest(**{key: paths[key] for key in ('jar', 'graph', 'config', 'source')}, registry=path)
                execution = LocalJavaBridge(manifest, java=self._native.java, timeout=self._native.timeout,
                                            heap_mb=self._native.heap_mb)
                adapter = RegisteredAppRequestBridge(execution)
                result = adapter.calculate('region_request', body,
                    {key: execution.manifest[key] for key in ('graph_version', 'source_version', 'policy_version')}, bypass_cache=True)
                validate_candidates(result, self._route_bounds)
                self.verify()
                result.update(**self.versions, region_scope=self.scope(), cache_policy='bypass_regional_snapshot')
                reference = dict(schema=1, **self.versions, app_request=copy.deepcopy(body))
                reference['request_binding'] = version(reference)
                result['plan_reference'] = reference
                result['request_binding'] = reference['request_binding']
                result['navigation_allowed'] = False
                result['app_preview'] = app_preview(result)
                result['app_preview']['region_scope'] = copy.deepcopy(result['region_scope'])
                for route in result['app_preview']['routes']:
                    route['routing_context']['scope'] = 'PINNED_OSM_SNAPSHOT_RECORDS_ONLY'
                    route['routing_context']['region_scope'] = copy.deepcopy(result['region_scope'])
                    route['avoidance_assessment']['claim'] = 'PINNED_OSM_SNAPSHOT_RECORDS_ONLY'
                return result
        finally:
            self._lock.release()

    def restore(self, reference):
        if not isinstance(reference, dict) or set(reference) != {'schema', 'graph_version', 'source_version',
                'policy_version', 'app_request', 'request_binding'} or type(reference['schema']) is not int or reference['schema'] != 1:
            raise Refused('regional_reference_contract')
        unsigned = {key: value for key, value in reference.items() if key != 'request_binding'}
        if version(unsigned) != reference['request_binding']:
            raise Refused('regional_reference_binding')
        return self.calculate(reference['app_request'], {key: reference[key] for key in self.versions})

    def scope(self):
        return dict(bounds=copy.deepcopy(self._bounds), route_bounds=copy.deepcopy(self._route_bounds),
                    export_evidence=copy.deepcopy(self._export), source_scope='PINNED_OSM_SNAPSHOT_RECORDS_ONLY',
                    observed_at_epoch=self._start, valid_until_epoch=self._end,
                    search_graph=('FULL_OBSERVED_EXTRACT_CANDIDATES_INSIDE_ROUTE_BOUNDS' if self._export is not None
                                  else 'ALL_OBSERVED_BASE_EDGES_INSIDE_BOUNDS'),
                    physical_camera_coverage='UNVERIFIED', snapshot_completeness_beyond_input='UNVERIFIED',
                    navigation_allowed=False, automatic_selection_allowed=False, production_migration='NO_GO')


def create_regional_app(region, *, password):
    """Explicit authenticated isolated HTTP factory; does not start a listener."""
    from flask import jsonify, request
    from werkzeug.exceptions import HTTPException
    from prototypes.graphhopper11.isolated_app import create_app
    if type(region) is not RegionalSnapshotPreview:
        raise Refused('regional_explicit_observed_factory_required')
    region.verify()
    # Reuse the existing Basic auth, same-origin guard, CSP, no-store headers
    # and bounded request reader. No default factory or production route changes.
    app = create_app(region._manifest, password=password)
    app.extensions['gh11_regional_snapshot'] = region

    def decode():
        def unique(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise Refused('regional_json_contract')
                result[key] = value
            return result
        try:
            if not request.is_json:
                raise Refused('regional_json_contract')
            return json.loads(request.get_data(), object_pairs_hook=unique)
        except (ValueError, UnicodeError):
            raise Refused('regional_json_contract') from None

    def refused(error):
        safe = {'version_changed', 'regional_source_validity_expired_or_future',
                'regional_request_outside_scope', 'regional_two_distinct_points_required',
                'regional_mandatory_camera_policy_required', 'regional_car_profile_required',
                'regional_json_contract', 'regional_reference_binding', 'regional_reference_contract',
                'transport_busy', 'transport_timeout', 'engine_refused'}
        reason = str(error) if str(error) in safe else 'regional_request_refused'
        code = 409 if reason == 'version_changed' else 503 if reason == 'transport_busy' else 504 if reason == 'transport_timeout' else 422
        return jsonify(success=False, reason=reason, navigation_allowed=False), code

    @app.get('/api/prototype/regional/context')
    def context():
        try:
            region.verify()
            return jsonify(success=True, versions=region.versions, region_scope=region.scope(), navigation_allowed=False)
        except Exception as error:
            return refused(error)

    @app.post('/api/prototype/regional/policy')
    @app.post('/api/prototype/regional/route')
    @app.post('/api/prototype/regional/restore')
    def complete():
        try:
            body = decode()
            if request.path.endswith('/restore'):
                result = region.restore(body)
            else:
                required = {'graph_version', 'source_version', 'policy_version', 'app_request'}
                if not isinstance(body, dict) or set(body) != required:
                    raise Refused('regional_json_contract')
                identities = {key: body[key] for key in region.versions}
                method = region.preflight if request.path.endswith('/policy') else region.calculate
                result = method(body['app_request'], identities)
            return jsonify(result)
        except HTTPException:
            raise
        except PolicyRefused as error:
            return jsonify(success=False, reason='mandatory_avoidance_unavailable', policy_report=error.report, navigation_allowed=False), 422
        except Exception as error:
            return refused(error)

    return app
