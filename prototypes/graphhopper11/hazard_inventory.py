"""Streaming public OSM XML observation counts; no association or routing authority."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from xml.parsers import expat


class InventoryRefused(ValueError):
    pass


def inventory_source(path, expected_sha256):
    """Read a regular, checksum-pinned XML snapshot with bounded parser state.

    Country PBFs must first be exported separately to XML. No subprocesses, graph
    imports, outputs, source modifications or network operations occur here.
    """
    if not isinstance(expected_sha256, str) or re.fullmatch(r'[0-9a-f]{64}', expected_sha256) is None:
        raise InventoryRefused('source_identity')
    counts = dict(nodes=0, ways=0, relations=0, speed_camera_nodes=0,
                  traffic_signal_nodes=0, maxspeed_relations=0,
                  traffic_signal_enforcement_relations=0, other_enforcement_relations=0,
                  unsupported_enforcement_role_layouts=0)
    stack, tags, roles = [], {}, {}
    object_children = 0
    parser = expat.ParserCreate()

    def refuse(*args):
        raise InventoryRefused('unsupported_xml_declaration')

    parser.StartDoctypeDeclHandler = refuse
    parser.EntityDeclHandler = refuse
    parser.ExternalEntityRefHandler = refuse

    def start(name, attrs):
        nonlocal object_children
        if len(attrs) > 32 or any(len(k) > 256 or len(v) > 4096 for k, v in attrs.items()):
            raise InventoryRefused('xml_attribute_limit')
        depth = len(stack)
        if depth == 0:
            if name != 'osm' or attrs.get('version') != '0.6':
                raise InventoryRefused('osm_root')
        elif depth == 1:
            if name not in ('node', 'way', 'relation', 'bounds'):
                raise InventoryRefused('osm_object')
            tags.clear()
            roles.clear()
            object_children = 0
            if name != 'bounds' and (not re.fullmatch(r'[1-9][0-9]{0,18}', attrs.get('id', ''))
                                     or attrs.get('visible') == 'false'):
                raise InventoryRefused('osm_object_identity')
        elif depth == 2:
            parent = stack[-1]
            allowed = {'node': ('tag',), 'way': ('tag', 'nd'), 'relation': ('tag', 'member')}
            if name not in allowed.get(parent, ()):
                raise InventoryRefused('osm_child')
            object_children += 1
            if object_children > 100000:
                raise InventoryRefused('osm_object_child_limit')
            if name == 'tag':
                if set(attrs) != {'k', 'v'} or attrs['k'] in tags or len(tags) >= 1024:
                    raise InventoryRefused('osm_tag_contract')
                tags[attrs['k']] = attrs['v']
            elif name == 'member':
                role = attrs.get('role', '')
                if len(roles) >= 1024 and role not in roles:
                    raise InventoryRefused('osm_role_limit')
                roles[role] = roles.get(role, 0) + 1
        else:
            raise InventoryRefused('osm_depth')
        stack.append(name)

    def end(name):
        if len(stack) == 2:
            if name == 'node':
                counts['nodes'] += 1
                counts['speed_camera_nodes'] += tags.get('highway') == 'speed_camera'
                counts['traffic_signal_nodes'] += tags.get('highway') == 'traffic_signals'
            elif name == 'way':
                counts['ways'] += 1
            elif name == 'relation':
                counts['relations'] += 1
                if tags.get('type') == 'enforcement':
                    kind = tags.get('enforcement')
                    key = {'maxspeed': 'maxspeed_relations',
                           'traffic_signals': 'traffic_signal_enforcement_relations'}.get(
                               kind, 'other_enforcement_relations')
                    counts[key] += 1
                    counts['unsupported_enforcement_role_layouts'] += roles != {'from': 1, 'to': 1, 'device': 1}
        stack.pop()

    def text(data):
        if data.strip():
            raise InventoryRefused('osm_text')

    parser.StartElementHandler, parser.EndElementHandler = start, end
    parser.CharacterDataHandler = text
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise InventoryRefused('source_not_regular')
        digest, size = hashlib.sha256(), 0
        try:
            while chunk := stream.read(65536):
                size += len(chunk)
                if size > before.st_size:
                    raise InventoryRefused('source_changed')
                digest.update(chunk)
                parser.Parse(chunk, False)
            parser.Parse(b'', True)
        except expat.ExpatError:
            raise InventoryRefused('invalid_osm_xml') from None
        if digest.hexdigest() != expected_sha256:
            raise InventoryRefused('source_checksum')
        stream.seek(0)
        after_digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        after = os.fstat(stream.fileno())
        if (after_digest != expected_sha256 or before.st_size != after.st_size or
                before.st_mtime_ns != after.st_mtime_ns or before.st_ctime_ns != after.st_ctime_ns):
            raise InventoryRefused('source_changed')
    return dict(schema=1, status='SOURCE_OBSERVATIONS_ONLY', source_sha256=expected_sha256,
                producer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                source_bytes=size, counts=counts, observation_counts_are_not_unique_hazards=True,
                reference_closure='UNVERIFIED', duplicate_object_ids='UNVERIFIED',
                road_direction_association='UNVERIFIED', graph_association='UNVERIFIED',
                coverage='UNVERIFIED', freshness='UNVERIFIED', issuer_trust='UNVERIFIED',
                route_preview_allowed=False, navigation_allowed=False,
                automatic_selection_allowed=False, production_migration='NO_GO')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True)
    parser.add_argument('--source-sha256', required=True)
    args = parser.parse_args()
    try:
        result = inventory_source(args.source, args.source_sha256)
    except (OSError, ValueError):
        print(json.dumps({'status': 'REFUSED', 'reason': 'source_inventory_failed',
                          'navigation_allowed': False, 'production_migration': 'NO_GO'}))
        raise SystemExit(1) from None
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
