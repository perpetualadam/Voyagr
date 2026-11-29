"""Bounded ordinary signal topology; no camera direction or live signal claim."""
import hashlib
from pathlib import Path
import xml.etree.ElementTree as ET

from prototypes.graphhopper11 import surface_policy as source
from prototypes.graphhopper11.crossing_association import ROAD_TYPES, _id, _grade_context, source_memberships
from prototypes.graphhopper11.surface_routing import SurfaceContext, _point, _line, _position, identity


def _verify_code():
    if hashlib.sha256(Path(__file__).read_bytes()).hexdigest() != _LOADED_VERSION:
        raise source.SurfaceRefused('signal_validator_changed')


def source_signals(snapshot):
    _verify_code()
    source_memberships(snapshot)  # Bounded XML object, ID, reference and history validation.
    data = source._read(snapshot._path)
    if hashlib.sha256(data).hexdigest() != snapshot.source_version:
        raise source.SurfaceRefused('signal_source_changed')
    root = ET.fromstring(data)
    ways = {_id(w.get('id')): {'refs': tuple(_id(n.get('ref')) for n in w.findall('nd')),
            'tags': source._element_tags(w)} for w in root.findall('way')}
    rows = []
    for node in root.findall('node'):
        tags = source._element_tags(node)
        signal_like = tags.get('highway') == 'traffic_signals' or any(
            'traffic_signals' in key.split(':') or ('highway' in key.split(':') and 'traffic_signals' in value)
            for key, value in tags.items())
        if not signal_like:
            continue
        node_id = _id(node.get('id'))
        parents = {wid: w for wid, w in ways.items() if node_id in w['refs'] and any('highway' in key.split(':') for key in w['tags'])}
        reason = None
        if tags.get('highway') != 'traffic_signals' or any(
                key == 'direction' or ':' in key or key in ('traffic_signals', 'enforcement', 'junction')
                for key in tags):
            reason = 'signal_direction_or_classification_unsupported'
        elif _grade_context(tags) or any(_grade_context(w['tags']) or any('conditional' in k.split(':') for k in w['tags']) for w in parents.values()):
            reason = 'signal_grade_or_conditional_context'
        elif not parents or any(w['tags'].get('highway') not in ROAD_TYPES or 'junction' in w['tags'] for w in parents.values()):
            reason = 'signal_supported_road_membership_required'
        elif any(any((m.get('type') == 'node' and m.get('ref') == str(node_id))
                or (m.get('type') == 'way' and m.get('ref') in {str(wid) for wid in parents})
                for m in r.findall('member')) for r in root.findall('relation')):
            reason = 'signal_relation_context_unsupported'
        rows.append({'osm_node_id': node_id, 'road_way_ids': sorted(parents),
                     'status': 'UNVERIFIED' if reason else 'SOURCE_SIGNAL_ON_SUPPORTED_ROADS',
                     'association_scope': 'all_source_road_memberships_at_signal_node',
                     'reason': reason, '_point': _point([float(node.get('lon')), float(node.get('lat'))])})
        if len(rows) > 64:
            raise source.SurfaceRefused('signal_observation_limits')
    snapshot.verify()
    _verify_code()
    return rows


def associate_inventory(bridge, rows, count):
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge
    if not isinstance(bridge, LocalJavaBridge) or not isinstance(bridge.surface_context, SurfaceContext):
        raise source.SurfaceRefused('signal_import_context_required')
    bridge.verify(check_source=True)
    context = bridge.surface_context
    if context.graph_version != bridge.manifest['graph_version'] or context.snapshot.source_version != bridge.manifest['source_version']:
        raise source.SurfaceRefused('signal_context_binding')
    if bridge._surface_inventory_identity is None:
        raise source.SurfaceRefused('signal_native_inventory_unprimed')
    context.verify()
    observations = source_signals(context.snapshot)
    inventory, _, digest = context.inventory(rows, count)
    if digest != bridge._surface_inventory_identity or identity(list(inventory.values())) != digest:
        raise source.SurfaceRefused('signal_native_inventory_changed')
    result = []
    for item in observations:
        row = {k: v for k, v in item.items() if k != '_point'}
        keys, matched = set(), set()
        if row['status'] == 'SOURCE_SIGNAL_ON_SUPPORTED_ROADS':
            for key, edge in inventory.items():
                if edge['osm_way_id'] not in row['road_way_ids']:
                    continue
                try:
                    _position(item['_point'], _line([_point(p) for p in edge['geometry']]))
                except source.SurfaceRefused:
                    continue
                matched.add(edge['osm_way_id'])
                keys.update((key, key ^ 1))
            if keys and matched == set(row['road_way_ids']):
                row['status'] = 'MATCHED_SOURCE_SIGNAL_AND_OBSERVED_EDGE'
            else:
                keys.clear()
                row.update(status='UNVERIFIED', reason='signal_imported_membership_missing')
        row['directed_edge_keys'] = sorted(keys)
        result.append(row)
    context.verify()
    bridge.verify(check_source=True)
    _verify_code()
    return {'schema': 1, 'source_version': context.snapshot.source_version, 'graph_version': context.graph_version,
            'validator_version': _LOADED_VERSION, 'inventory_identity': digest,
            'import_receipt_identity': identity(dict(context.receipt)), 'signals': result,
            'hazard_coverage': 'UNVERIFIED', 'freshness': 'UNVERIFIED', 'live_signal_state': 'UNVERIFIED',
            'routing_allowed': False, 'navigation_allowed': False, 'automatic_selection_allowed': False,
            'production_migration': 'NO_GO'}


_LOADED_VERSION = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
