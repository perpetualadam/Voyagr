"""Bounded raw-source surface checks only; never a routing capability or attestation.

No endpoint, model activation, graph mutation, PBF reader or location input. Callers
must independently prove graph/source-way association before using observations.
"""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from types import MappingProxyType
import xml.etree.ElementTree as ET

MAX_SOURCE_BYTES = 8 * 1024 * 1024
MAX_WAYS = 4096
MAX_OBSERVATIONS = 20000
# Deliberate mapped-paving policy, not a roughness or vehicle-suitability policy.
PAVED = MappingProxyType({'paved':'PAVED', 'asphalt':'ASPHALT', 'concrete':'CONCRETE',
    'paving_stones':'PAVING_STONES', 'cobblestone':'COBBLESTONE', 'metal':'PAVED',
    'sett':'COBBLESTONE', 'unhewn_cobblestone':'COBBLESTONE'})
EXCLUDED = MappingProxyType({'unpaved':'UNPAVED', 'compacted':'COMPACTED',
    'fine_gravel':'FINE_GRAVEL', 'gravel':'GRAVEL', 'ground':'GROUND', 'dirt':'DIRT',
    'grass':'GRASS', 'sand':'SAND', 'wood':'WOOD', 'earth':'DIRT',
    'pebblestone':'GRAVEL', 'grass_paver':'GRASS'})
AUTHORITY = MappingProxyType({'routing_allowed':False, 'navigation_allowed':False,
             'mandatory_avoidance':'UNVERIFIED', 'production_migration':'NO_GO'})


class SurfaceRefused(ValueError):
    """Stable safe reason codes; never echo paths, raw tags or provider bodies."""


def _hash(value):
    return hashlib.sha256(value).hexdigest()


def _identity(value):
    return _hash(json.dumps(value, sort_keys=True, separators=(',', ':')).encode())


def _sha(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None


def _way_id(value):
    return type(value) is int and 0 < value <= 2**63-1


def _tags(tags):
    if (not isinstance(tags, (dict, type(MappingProxyType({})))) or len(tags)>128
            or any(not isinstance(k,str) or not k or len(k)>256 or k.strip()!=k
                   or not isinstance(v,str) or len(v)>4096
                   or any(ord(c)<32 for c in k+v) for k,v in tags.items())):
        raise SurfaceRefused('surface_tags_contract')
    return dict(tags)


def _surface_context(key):
    return 'surface' in key.lower().split(':')


def classify_tags(tags):
    """Observe exact raw tags. Positive classification alone grants no authority."""
    tags = _tags(tags)
    value = tags.get('surface')
    classification, reason, observed = 'UNVERIFIED', 'surface_missing', None
    if any(key!='surface' and _surface_context(key) for key in tags):
        reason = 'surface_context_unsupported'
    elif not value:
        observed = 'MISSING'
    elif ':' in value or ';' in value or value.strip()!=value:
        reason = 'surface_syntax_ambiguous'
    elif value in PAVED:
        classification, reason, observed = 'EXPLICIT_MAPPED_PAVED', 'surface_allowlisted', PAVED[value]
    elif value in EXCLUDED:
        classification, reason, observed = 'EXCLUDED_SURFACE', 'surface_not_allowlisted', EXCLUDED[value]
    else:
        reason, observed = 'surface_unrecognized', 'OTHER'
    return {'classification':classification, 'reason':reason, 'expected_surface':observed,
            'raw_tags_identity':_identity(tags), **AUTHORITY}


def _read(path):
    try:
        # No-follow protects the final component; no operator path is exposed to an API.
        fd = os.open(path, os.O_RDONLY | getattr(os,'O_NOFOLLOW',0) | getattr(os,'O_NONBLOCK',0))
        with os.fdopen(fd,'rb') as stream:
            info=os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size>MAX_SOURCE_BYTES:
                raise SurfaceRefused('surface_source_limits')
            data=stream.read(MAX_SOURCE_BYTES+1)
        if len(data)>MAX_SOURCE_BYTES:
            raise SurfaceRefused('surface_source_limits')
        return data
    except OSError:
        raise SurfaceRefused('surface_source_unavailable') from None


def _validator_version():
    return _hash(Path(__file__).read_bytes())


def _element_tags(element):
    result={}
    for tag in element.findall('tag'):
        if set(tag.attrib)!={'k','v'} or tag.attrib['k'] in result:
            raise SurfaceRefused('surface_source_tags_contract')
        result[tag.attrib['k']]=tag.attrib['v']
    return _tags(result)


@dataclass(frozen=True)
class SourceSnapshot:
    """In-process operator snapshot, not a signed or client-supplied certificate."""
    _path: Path
    source_version: str
    validator_version: str
    _ways: object

    def verify(self):
        if _hash(_read(self._path))!=self.source_version:
            raise SurfaceRefused('surface_source_changed')
        if _validator_version()!=self.validator_version:
            raise SurfaceRefused('surface_validator_changed')

    def classify_way(self, way_id):
        self.verify()
        result=self._classify_way(way_id)
        self.verify()
        return result

    def _classify_way(self, way_id):
        if not _way_id(way_id):
            raise SurfaceRefused('surface_way_contract')
        if way_id not in self._ways:
            raise SurfaceRefused('surface_way_missing')
        return {'osm_way_id':way_id, 'source_version':self.source_version,
                'validator_version':self.validator_version, **classify_tags(self._ways[way_id])}


def load_source(path, expected_sha256):
    """Read a small operator-owned OSM XML snapshot, with no graph/import fallback.

    Surface-bearing node/relation contexts refuse the snapshot; no such context
    is silently discarded. PBF/history/general import lineage is not implemented.
    """
    if not _sha(expected_sha256):
        raise SurfaceRefused('surface_source_version_contract')
    path=Path(path)
    if path.is_symlink():
        raise SurfaceRefused('surface_source_symlink')
    data=_read(path)
    if _hash(data)!=expected_sha256:
        raise SurfaceRefused('surface_source_mismatch')
    try:
        text=data.decode('utf-8-sig')
    except UnicodeDecodeError:
        raise SurfaceRefused('surface_source_xml_contract') from None
    if '\x00' in text or '<!DOCTYPE' in text.upper() or '<!ENTITY' in text.upper():
        raise SurfaceRefused('surface_source_xml_contract')
    try:
        root=ET.fromstring(text)
    except ET.ParseError:
        raise SurfaceRefused('surface_source_xml_contract') from None
    if root.tag!='osm' or root.get('version')!='0.6' or sum(1 for _ in root.iter())>100000:
        raise SurfaceRefused('surface_source_xml_contract')
    ways={}
    for element in root:
        if element.tag not in ('bounds','node','way','relation'):
            raise SurfaceRefused('surface_source_xml_contract')
        children={'bounds':set(),'node':{'tag'},'way':{'tag','nd'},'relation':{'tag','member'}}[element.tag]
        if any(child.tag not in children for child in element):
            raise SurfaceRefused('surface_source_xml_contract')
        tags=_element_tags(element)
        if element.tag!='way':
            if any(_surface_context(key) for key in tags):
                raise SurfaceRefused('surface_nonway_context_unsupported')
            continue
        raw_id=element.get('id','')
        if not re.fullmatch('[1-9][0-9]{0,18}',raw_id) or not _way_id(int(raw_id)):
            raise SurfaceRefused('surface_way_contract')
        way_id=int(raw_id)
        if (way_id in ways or len(ways)>=MAX_WAYS or element.get('visible','true')!='true'
                or element.get('action')=='delete' or any(child.tag not in ('tag','nd') for child in element)):
            raise SurfaceRefused('surface_source_way_contract')
        ways[way_id]=MappingProxyType(tags)
    if not ways:
        raise SurfaceRefused('surface_source_empty')
    snapshot=SourceSnapshot(path,expected_sha256,_LOADED_VALIDATOR_VERSION,MappingProxyType(ways))
    snapshot.verify()
    return snapshot


def validate_observed_surfaces(snapshot, observations, *, source_version, graph_version, expected_graph_version):
    """Compare observations with raw source only. Graph membership remains unproved.

    Requires original directed edge keys from a future trusted adapter; accepting
    these scalar observations is not proof that any route traversed those edges.
    """
    if not isinstance(snapshot,SourceSnapshot):
        raise SurfaceRefused('surface_snapshot_contract')
    snapshot.verify()
    if source_version!=snapshot.source_version:
        raise SurfaceRefused('surface_source_binding')
    if not _sha(graph_version) or not _sha(expected_graph_version) or graph_version!=expected_graph_version:
        raise SurfaceRefused('surface_graph_binding')
    if not isinstance(observations,list) or not 1<=len(observations)<=MAX_OBSERVATIONS:
        raise SurfaceRefused('surface_observation_limits')
    batch=tuple(observations)
    if not 1<=len(batch)<=MAX_OBSERVATIONS:
        raise SurfaceRefused('surface_observation_limits')
    seen={}; checked_sources={}; rows=[]
    for supplied in batch:
        item=dict(supplied) if isinstance(supplied,dict) else supplied
        if (not isinstance(item,dict) or set(item)!={'edge_key','osm_way_id','surface'}
                or type(item['edge_key']) is not int or not 0<=item['edge_key']<2**31
                or not _way_id(item['osm_way_id']) or not isinstance(item['surface'],str)):
            raise SurfaceRefused('surface_observation_contract')
        way_id=item['osm_way_id']
        if way_id not in checked_sources:
            checked_sources[way_id]=snapshot._classify_way(way_id)
        source=checked_sources[way_id]
        if source['classification']!='EXPLICIT_MAPPED_PAVED':
            raise SurfaceRefused(source['reason'])
        if source['expected_surface']!=item['surface']:
            raise SurfaceRefused('surface_observation_mismatch')
        # The imported GH11.1 surface and OSM-way attributes are non-directional.
        base=item['edge_key']//2; identity=(item['osm_way_id'],item['surface'])
        if base in seen and seen[base]!=identity:
            raise SurfaceRefused('surface_edge_identity_conflict')
        seen[base]=identity
        rows.append({'edge_key':item['edge_key'],'osm_way_id':item['osm_way_id'],
                     'surface':item['surface'],'raw_tags_identity':source['raw_tags_identity']})
    snapshot.verify()
    return {'schema':1, 'status':'PASS_SOURCE_SURFACE_CHECKS_ONLY', 'source_version':source_version,
            'graph_version':graph_version, 'validator_version':snapshot.validator_version,
            'graph_association':'UNVERIFIED', 'route_traversal':'UNVERIFIED', 'surface_coverage':'UNVERIFIED',
            'observations':rows, 'observations_identity':_identity(rows), **AUTHORITY}


# A running process cannot mint a new validator identity after an in-place code update.
_LOADED_VALIDATOR_VERSION = _validator_version()
