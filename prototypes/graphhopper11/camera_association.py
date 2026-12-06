"""Bounded enforcement-relation observations; never routing or warning authority.

Explicit from/to source membership only. Device proximity, camera bearings and
ordinary signal tags cannot establish an enforced driving direction.
"""
import hashlib
from pathlib import Path
from types import MappingProxyType
import xml.etree.ElementTree as ET

from prototypes.graphhopper11 import surface_policy as source
from prototypes.graphhopper11.crossing_association import ROAD_TYPES, _id, _grade_context, source_memberships
from prototypes.graphhopper11.surface_routing import SurfaceContext, _point, _line, _position, identity

KINDS = MappingProxyType({'maxspeed': 'speed_cameras', 'traffic_signals': 'red_light_cameras'})
AUTHORITY = MappingProxyType({'routing_allowed': False, 'navigation_allowed': False,
    'automatic_selection_allowed': False, 'mandatory_avoidance': 'UNVERIFIED',
    'hazard_coverage': 'UNVERIFIED', 'freshness': 'UNVERIFIED',
    'route_traversal': 'UNVERIFIED', 'production_migration': 'NO_GO'})


def _verify_code():
    if hashlib.sha256(Path(__file__).read_bytes()).hexdigest() != _LOADED_VERSION:
        raise source.SurfaceRefused('camera_validator_changed')


def _conditional(tags):
    return any('conditional' in key.split(':') or key.startswith('enforcement:') for key in tags)


def _camera_marker(tags):
    """Recognized hints must remain visible even when their form is unsupported."""
    return (tags.get('highway') == 'speed_camera' or tags.get('type') == 'enforcement'
            or any(key.split(':')[0] == 'enforcement' for key in tags))


def source_relations(snapshot):
    """Source-only role observations, with the existing strict XML/ID budgets."""
    _verify_code()
    source_memberships(snapshot)  # Common bounded object/ID/history checks only.
    data = source._read(snapshot._path)
    if hashlib.sha256(data).hexdigest() != snapshot.source_version:
        raise source.SurfaceRefused('camera_source_changed')
    root = ET.fromstring(data)
    nodes = {_id(n.get('id')): n for n in root.findall('node')}
    ways = {_id(w.get('id')): {'refs': tuple(_id(n.get('ref')) for n in w.findall('nd')),
                              'tags': source._element_tags(w)} for w in root.findall('way')}
    rows, covered, signal_devices = [], set(), set()
    for relation in root.findall('relation'):
        tags = source._element_tags(relation)
        if not _camera_marker(tags):
            continue
        roles = {}
        for member in relation.findall('member'):
            roles.setdefault(member.get('role'), []).append((member.get('type'), _id(member.get('ref'))))
        devices = [ref for kind, ref in roles.get('device', []) if kind == 'node']
        covered.update(devices)
        if tags.get('type') == 'enforcement' and tags.get('enforcement') == 'traffic_signals':
            signal_devices.update(devices)
        row = {'osm_relation_id': _id(relation.get('id')), 'device_node_ids': devices,
               'category': KINDS.get(tags.get('enforcement')), 'status': 'UNVERIFIED',
               'reason': None, 'raw_tags_identity': identity(tags)}
        reason = None
        if tags.get('type') != 'enforcement' or row['category'] is None:
            reason = 'camera_enforcement_kind_unsupported'
        elif _conditional(tags) or _grade_context(tags):
            reason = 'camera_relation_context_unsupported'
        elif (set(roles) != {'from', 'to', 'device'} or any(len(value) != 1 or value[0][0] != 'node' for value in roles.values())):
            reason = 'camera_explicit_role_triplet_required'
        else:
            start, end, device = (roles[role][0][1] for role in ('from', 'to', 'device'))
            row.update(from_node_id=start, to_node_id=end)
            if len({start, end, device}) != 3 or any(ref not in nodes for ref in (start, end, device)):
                reason = 'camera_role_nodes_missing_or_repeated'
            else:
                device_tags = source._element_tags(nodes[device])
                expected = {'speed_camera'} if row['category'] == 'speed_cameras' else {'traffic_signals', 'speed_camera'}
                if device_tags.get('highway') not in expected:
                    reason = 'camera_device_kind_unverified'
                elif any(_conditional(source._element_tags(nodes[ref])) or _grade_context(source._element_tags(nodes[ref])) for ref in (start, end, device)):
                    reason = 'camera_node_context_unsupported'
                else:
                    common = [wid for wid, way in ways.items()
                              if 'highway' in way['tags'] and start in way['refs'] and end in way['refs']]
                    if len(common) != 1:
                        reason = 'camera_single_source_road_unverified'
                    else:
                        wid = common[0]; way = ways[wid]
                        first, last = way['refs'].index(start), way['refs'].index(end)
                        interior = way['refs'][min(first, last)+1:max(first, last)]
                        if way['tags']['highway'] not in ROAD_TYPES or _conditional(way['tags']) or _grade_context(way['tags']):
                            reason = 'camera_road_context_unsupported'
                        elif any(_conditional(source._element_tags(nodes[node])) or _grade_context(source._element_tags(nodes[node])) for node in interior):
                            reason = 'camera_interval_node_context_unsupported'
                        elif any(node in other['refs'] for other_id, other in ways.items()
                                 if other_id != wid and 'highway' in other['tags'] for node in interior):
                            reason = 'camera_interior_junction_unsupported'
                        else:
                            row.update(status='SOURCE_EXPLICIT_ENFORCEMENT_ROLES', osm_way_id=wid,
                                source_order_forward=first < last,
                                _from=_point([float(nodes[start].get('lon')), float(nodes[start].get('lat'))]),
                                _to=_point([float(nodes[end].get('lon')), float(nodes[end].get('lat'))]))
        row['reason'] = reason
        rows.append(row)
    for way_id, way in sorted(ways.items()):
        if _camera_marker(way['tags']):
            rows.append({'osm_way_id': way_id, 'device_node_ids': [], 'category': None,
                         'status': 'UNVERIFIED', 'reason': 'camera_way_marker_unsupported',
                         'raw_tags_identity': identity(way['tags'])})
    for node_id, node in sorted(nodes.items()):
        tags = source._element_tags(node)
        # A supported relation can cover an ordinary camera node, but it cannot
        # explain an unsupported node-level enforcement object.
        if (node_id not in covered and _camera_marker(tags)) or tags.get('type') == 'enforcement':
            rows.append({'device_node_ids': [node_id], 'category': None, 'status': 'UNVERIFIED',
                         'reason': 'camera_explicit_relation_required'})
    if len(rows) > 64:
        raise source.SurfaceRefused('camera_observation_limits')
    signals = sorted(node_id for node_id, node in nodes.items()
                     if source._element_tags(node).get('highway') == 'traffic_signals' and node_id not in signal_devices)
    snapshot.verify(); _verify_code()
    return rows, signals


def associate_inventory(bridge, rows, count):
    """Propose directional keys overlapping explicit relation intervals only.

    Requires the retained digest from actual independently validated native work.
    This report cannot activate any camera avoidance category or live warning.
    """
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge
    if not isinstance(bridge, LocalJavaBridge) or not isinstance(bridge.surface_context, SurfaceContext):
        raise source.SurfaceRefused('camera_import_context_required')
    bridge.verify(check_source=True)
    context = bridge.surface_context
    if (context.graph_version != bridge.manifest['graph_version'] or
            context.snapshot.source_version != bridge.manifest['source_version']):
        raise source.SurfaceRefused('camera_context_binding')
    if bridge._surface_inventory_identity is None:
        raise source.SurfaceRefused('camera_native_inventory_unprimed')
    context.verify()
    memberships, signals = source_relations(context.snapshot)
    inventory, _, digest = context.inventory(rows, count)
    if digest != bridge._surface_inventory_identity or identity(list(inventory.values())) != digest:
        raise source.SurfaceRefused('camera_native_inventory_changed')
    observations = []
    for item in memberships:
        row = {key: value for key, value in item.items() if not key.startswith('_')}
        keys = []
        if item['status'] == 'SOURCE_EXPLICIT_ENFORCEMENT_ROLES':
            try:
                line = _line(context.ways[item['osm_way_id']])
                start, end = _position(item['_from'], line), _position(item['_to'], line)
                if start == end: raise source.SurfaceRefused('camera_empty_interval')
                lo, hi = sorted((start, end)); segments = []
                for key, edge in inventory.items():
                    if edge['osm_way_id'] != item['osm_way_id']: continue
                    first, last = (_position(_point(point), line) for point in (edge['geometry'][0], edge['geometry'][-1]))
                    a, b = max(lo, min(first, last)), min(hi, max(first, last))
                    if a < b:
                        directed = key if (last > first) == (end > start) else key ^ 1
                        segments.append((a, b, directed))
                cursor = lo
                for a, b, key in sorted(segments):
                    if a != cursor: raise source.SurfaceRefused('camera_inventory_interval_gap_or_overlap')
                    cursor = b; keys.append(key)
                if cursor != hi: raise source.SurfaceRefused('camera_inventory_interval_missing')
                if end < start: keys.reverse()
                row.update(status='MATCHED_EXPLICIT_RELATION_AND_OBSERVED_DIRECTION',
                    source_interval=[str(start), str(end)], direction_method='explicit_relation_roles_only',
                    numeric_bearings_used=False)
            except source.SurfaceRefused:
                row.update(status='UNVERIFIED', reason='camera_directed_interval_unverified'); keys = []
        row['candidate_directed_edge_keys'] = keys
        observations.append(row)
    context.verify(); bridge.verify(check_source=True); _verify_code()
    return {'schema': 1, 'scope': 'bounded_relation_and_observed_direction_only',
            'source_version': context.snapshot.source_version, 'graph_version': context.graph_version,
            'validator_version': _LOADED_VERSION, 'inventory_identity': digest,
            'import_receipt_identity': identity(dict(context.receipt)), 'observations': observations,
            'signal_nodes_without_red_light_relation': signals,
            'edge_key_scope': 'current_loaded_graph_only', **AUTHORITY}


_LOADED_VERSION = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
