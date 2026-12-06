"""Bounded source-node -> observed imported-edge railway crossing association.

Diagnostic only: no routing policy activation, endpoint, graph writes or nearest
road inference. Complete inventory and observed-import checks reuse SurfaceContext.
"""
import hashlib
from pathlib import Path
import xml.etree.ElementTree as ET

from prototypes.graphhopper11 import surface_policy as source
from prototypes.graphhopper11.surface_routing import (
    SurfaceContext, _point, _line, _position, identity, MAX_WAYS,
)

ROAD_TYPES = frozenset(('motorway', 'motorway_link', 'trunk', 'trunk_link',
                       'primary', 'primary_link', 'secondary', 'secondary_link',
                       'tertiary', 'tertiary_link', 'unclassified', 'residential',
                       'living_street', 'service', 'track', 'road'))
FOOT_TYPES = frozenset(('footway', 'path', 'steps', 'cycleway', 'bridleway', 'pedestrian'))
RAIL_TYPES = frozenset(('rail', 'light_rail', 'narrow_gauge', 'tram'))
AUTHORITY = {'routing_allowed': False, 'navigation_allowed': False,
             'automatic_selection_allowed': False, 'mandatory_avoidance': 'UNVERIFIED',
             'hazard_coverage': 'UNVERIFIED', 'route_traversal': 'UNVERIFIED',
             'production_migration': 'NO_GO'}


def _verify_code():
    if hashlib.sha256(Path(__file__).read_bytes()).hexdigest() != _LOADED_VERSION:
        raise source.SurfaceRefused('crossing_validator_changed')


def _id(value):
    try:
        parsed = int(value)
    except (ValueError, TypeError):
        raise source.SurfaceRefused('crossing_source_id') from None
    if str(parsed) != value or not source._way_id(parsed):
        raise source.SurfaceRefused('crossing_source_id')
    return parsed


def _grade_context(tags):
    return any(key.split(':')[0] in ('bridge', 'tunnel', 'layer', 'level') for key in tags)


def source_memberships(snapshot):
    """Exact source topology only; no imported-edge or general coverage claim."""
    if not isinstance(snapshot, source.SourceSnapshot):
        raise source.SurfaceRefused('crossing_source_contract')
    _verify_code()
    snapshot.verify()
    data = source._read(snapshot._path)
    if hashlib.sha256(data).hexdigest() != snapshot.source_version:
        raise source.SurfaceRefused('crossing_source_changed')
    root = ET.fromstring(data)
    nodes, ways, relations = {}, {}, []
    for element in root:
        if element.tag == 'bounds':
            continue
        item_id = _id(element.get('id'))
        if element.get('visible', 'true') != 'true' or element.get('action') == 'delete':
            raise source.SurfaceRefused('crossing_source_history')
        tags = source._element_tags(element)
        if element.tag == 'node':
            if item_id in nodes or len(nodes) >= 4096:
                raise source.SurfaceRefused('crossing_source_nodes')
            try:
                point = _point([float(element.attrib['lon']), float(element.attrib['lat'])])
            except (KeyError, ValueError, OverflowError):
                raise source.SurfaceRefused('crossing_source_coordinates') from None
            nodes[item_id] = {'point': point, 'tags': tags}
        elif element.tag == 'way':
            refs = tuple(_id(child.get('ref')) for child in element.findall('nd'))
            # A simple closed way repeats its first node exactly once at the end.
            unique_refs = refs[:-1] if len(refs) >= 4 and refs[0] == refs[-1] else refs
            if item_id in ways or len(ways) >= MAX_WAYS or len(refs) < 2 or len(set(unique_refs)) != len(unique_refs):
                raise source.SurfaceRefused('crossing_source_ways')
            ways[item_id] = {'refs': refs, 'tags': tags}
        elif element.tag == 'relation':
            if len(relations) >= 64 or any(item_id == _id(r.get('id')) for r in relations):
                raise source.SurfaceRefused('crossing_relation_limits')
            for member in element.findall('member'):
                if member.get('type') not in ('node', 'way', 'relation'):
                    raise source.SurfaceRefused('crossing_relation_contract')
                _id(member.get('ref'))
            relations.append(element)
    if (sum(len(way['refs']) for way in ways.values()) > 4096
            or sum(len(r.findall('member')) for r in relations) > 4096):
        raise source.SurfaceRefused('crossing_source_limits')
    if any(ref not in nodes for way in ways.values() for ref in way['refs']):
        raise source.SurfaceRefused('crossing_source_missing_node')
    rows = []
    for node_id, node in sorted(nodes.items()):
        tags = node['tags']
        kind = tags.get('railway')
        if kind not in ('level_crossing', 'crossing'):
            # Conditional/namespaced/novel crossing classifications are not absence.
            if any('crossing' in value for key, value in tags.items() if 'railway' in key.split(':')):
                raise source.SurfaceRefused('crossing_source_classification')
            continue
        parents = {wid: way for wid, way in ways.items() if node_id in way['refs']}
        roads = {wid: way for wid, way in parents.items() if 'highway' in way['tags']}
        rails = {wid: way for wid, way in parents.items() if way['tags'].get('railway') in RAIL_TYPES}
        reason = None
        if (any(key != 'railway' and 'railway' in key.split(':') for key in tags)
                or any(key != 'railway' and 'railway' in key.split(':')
                       for way in parents.values() for key in way['tags'])):
            reason = 'crossing_classification_context'
        elif _grade_context(tags) or any(_grade_context(w['tags']) for w in parents.values()):
            reason = 'crossing_grade_context'
        elif any(any((member.get('type') == 'node' and member.get('ref') == str(node_id))
                     or (member.get('type') == 'way' and member.get('ref') in {str(wid) for wid in parents})
                     for member in relation.findall('member')) for relation in relations):
            reason = 'crossing_relation_context'
        elif not rails or not roads:
            reason = 'crossing_shared_road_rail_node_missing'
        elif any(w['tags']['highway'] not in ROAD_TYPES | FOOT_TYPES for w in roads.values()):
            reason = 'crossing_road_kind_unknown'
        foot_only = bool(roads) and all(w['tags']['highway'] in FOOT_TYPES for w in roads.values())
        if any(any(key.split(':')[0] in ('motor_vehicle', 'motorcar', 'vehicle', 'access')
                   for key in w['tags']) for w in roads.values() if w['tags']['highway'] in FOOT_TYPES):
            reason = 'crossing_foot_access_context'
        if not foot_only and kind == 'crossing':
            reason = reason or 'crossing_pedestrian_tag_on_road'
        rows.append({'osm_node_id': node_id, 'kind': kind,
                     'road_way_ids': sorted(wid for wid, w in roads.items() if w['tags']['highway'] in ROAD_TYPES),
                     'rail_way_ids': sorted(rails), 'foot_way_ids': sorted(wid for wid, w in roads.items() if w['tags']['highway'] in FOOT_TYPES),
                     'status': 'UNVERIFIED' if reason else 'FOOTPATH_ONLY' if foot_only else 'SOURCE_SHARED_NODE',
                     'reason': reason, '_point': node['point']})
        if len(rows) > 64:
            raise source.SurfaceRefused('crossing_source_limits')
    snapshot.verify()
    _verify_code()
    return rows


def associate_inventory(bridge, rows, count):
    """Match observed complete base inventory to exact shared source topology.

    Observations are operator inputs, not signed graph evidence or HTTP authority.
    Missing/ambiguous associations retain UNVERIFIED, never nearest-road guesses.
    Both directed keys are reported; this is not camera-direction interpretation.
    """
    from prototypes.graphhopper11.isolated_app import LocalJavaBridge
    if not isinstance(bridge, LocalJavaBridge) or not isinstance(bridge.surface_context, SurfaceContext):
        raise source.SurfaceRefused('crossing_import_context_required')
    bridge.verify(check_source=True)
    context = bridge.surface_context
    if (context.graph_version != bridge.manifest['graph_version']
            or context.snapshot.source_version != bridge.manifest['source_version']):
        raise source.SurfaceRefused('crossing_context_binding')
    if bridge._surface_inventory_identity is None:
        raise source.SurfaceRefused('crossing_native_inventory_unprimed')
    context.verify()
    memberships = source_memberships(context.snapshot)
    inventory, _, inventory_identity = context.inventory(rows, count)
    if (inventory_identity != bridge._surface_inventory_identity
            or identity(list(inventory.values())) != inventory_identity):
        raise source.SurfaceRefused('crossing_native_inventory_changed')
    result = []
    for item in memberships:
        row = {key: value for key, value in item.items() if key != '_point'}
        keys, matched = set(), set()
        if row['status'] == 'SOURCE_SHARED_NODE':
            for key, edge in inventory.items():
                if edge['osm_way_id'] not in row['road_way_ids']:
                    continue
                line = _line([_point(point) for point in edge['geometry']])
                try:
                    _position(item['_point'], line)
                except source.SurfaceRefused:
                    continue
                matched.add(edge['osm_way_id'])
                keys.update((key, key ^ 1))
            if matched == set(row['road_way_ids']):
                row['status'] = 'MATCHED_SHARED_SOURCE_NODE_AND_OBSERVED_EDGE'
            else:
                row.update(status='UNVERIFIED', reason='crossing_imported_road_membership_missing')
                keys.clear()
        row['directed_edge_keys'] = sorted(keys)
        result.append(row)
    context.verify()
    bridge.verify(check_source=True)
    _verify_code()
    return {'schema': 1, 'scope': 'bounded_source_topology_and_observed_geometry_only',
            'source_version': context.snapshot.source_version, 'graph_version': context.graph_version,
            'validator_version': _LOADED_VERSION, 'inventory_identity': inventory_identity,
            'import_receipt_identity': identity(dict(context.receipt)), 'crossings': result, **AUTHORITY}


_LOADED_VERSION = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
