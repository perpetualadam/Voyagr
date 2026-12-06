"""Observed small-XML imports and exact quantized source-edge association only.

Operator preparation is separate from the read-only service. No PBF, downloads,
production changes, geometry proximity inference or client-supplied certificates.
"""
from fractions import Fraction
import copy
import hashlib
import json
import math
from pathlib import Path
import shutil
import tempfile
from types import MappingProxyType
import xml.etree.ElementTree as ET

from prototypes.graphhopper11 import surface_policy as surface

MAX_EDGES = 512
MAX_POINTS = 4096
from prototypes.graphhopper11.regional_bounds import SOURCE_WAY_LIMIT

MAX_WAYS = SOURCE_WAY_LIMIT


def identity(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def _point(point):
    if (not isinstance(point,(list,tuple)) or len(point)!=2 or
            any(type(v) not in (int,float) or not math.isfinite(v) for v in point) or
            abs(point[0])>180 or abs(point[1])>90):
        raise surface.SurfaceRefused('surface_geometry_contract')
    return tuple(int(round(v*10**7)) for v in point)


def _line(points):
    result=[]
    for point in points:
        if result and result[-1]==point:
            continue
        while len(result)>1:
            a,b=result[-2:];c=point
            cross=(b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])
            dot=(b[0]-a[0])*(c[0]-b[0])+(b[1]-a[1])*(c[1]-b[1])
            if cross or dot<0:break
            result.pop()
        result.append(point)
    return tuple(result)


def _position(point,line):
    found=set()
    for i,(a,b) in enumerate(zip(line,line[1:])):
        if (point[0]-a[0])*(b[1]-a[1])!=(point[1]-a[1])*(b[0]-a[0]):continue
        axis=0 if b[0]!=a[0] else 1
        fraction=Fraction(point[axis]-a[axis],b[axis]-a[axis])
        if 0<=fraction<=1:found.add(i+fraction)
    if len(found)!=1:raise surface.SurfaceRefused('surface_virtual_geometry_unverified')
    return found.pop()


def _check_interval(shape,part):
    line=_line([_point(p) for p in shape]);observed=_line([_point(p) for p in part])
    if len(observed)<2:raise surface.SurfaceRefused('surface_virtual_geometry_unverified')
    start,end=_position(observed[0],line),_position(observed[-1],line)
    if end<=start:raise surface.SurfaceRefused('surface_virtual_geometry_unverified')
    expected=[observed[0]]+[point for i,point in enumerate(line) if start<i<end]+[observed[-1]]
    if _line(expected)!=observed:raise surface.SurfaceRefused('surface_virtual_geometry_unverified')


def source_geometry(snapshot):
    snapshot.verify()
    data=surface._read(snapshot._path)
    if hashlib.sha256(data).hexdigest()!=snapshot.source_version:
        raise surface.SurfaceRefused('surface_source_changed')
    root=ET.fromstring(data)
    nodes={};ways={};count=0
    try:
        for node in root.findall('node'):
            key=int(node.attrib['id'])
            if key<=0 or key in nodes:raise ValueError()
            nodes[key]=_point([float(node.attrib['lon']),float(node.attrib['lat'])])
        if len(nodes)>MAX_POINTS:raise ValueError()
        for way in root.findall('way'):
            points=tuple(nodes[int(node.attrib['ref'])] for node in way.findall('nd'))
            unique_points = points[:-1] if len(points) >= 4 and points[0] == points[-1] else points
            if len(points)<2 or len(set(unique_points))!=len(unique_points):raise ValueError()
            count+=len(points)
            ways[int(way.attrib['id'])]=points
        if not 1<=len(ways)<=MAX_WAYS or count>MAX_POINTS:raise ValueError()
    except (KeyError,ValueError,OverflowError):
        raise surface.SurfaceRefused('surface_source_geometry_unverified') from None
    snapshot.verify()
    return ways


class SurfaceContext:
    def __init__(self,manifest,registry):
        self.snapshot=surface.load_source(manifest['paths']['source'],manifest['source_version'])
        self.ways=MappingProxyType(source_geometry(self.snapshot))
        self.graph_version=manifest['graph_version']
        receipt=registry.get('observed_surface_import')
        expected={'schema':1,'import_observed':True,'returncode':0,
            'source_version':manifest['source_version'],'graph_version':self.graph_version,
            'config_sha256':manifest['hashes']['config'],'engine_sha256':manifest['engine_sha256'],
            'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
        if (not isinstance(receipt,dict) or set(receipt)!=set(expected)|{'log_sha256'}
                or any(type(receipt.get(k)) is not type(v) or receipt.get(k)!=v for k,v in expected.items())):
            raise surface.SurfaceRefused('surface_import_unverified')
        log=Path(manifest['paths']['source']).parent/'surface-import.log'
        if not surface._sha(receipt['log_sha256']) or hashlib.sha256(surface._read(log)).hexdigest()!=receipt['log_sha256']:
            raise surface.SurfaceRefused('surface_import_unverified')
        self.receipt=MappingProxyType(copy.deepcopy(receipt))
        self.log=log
        self.allowed=tuple(sorted(way for way in self.ways
            if self.snapshot._classify_way(way)['classification']=='EXPLICIT_MAPPED_PAVED'))

    def verify(self):
        self.snapshot.verify()
        if hashlib.sha256(surface._read(self.log)).hexdigest()!=self.receipt['log_sha256']:
            raise surface.SurfaceRefused('surface_import_unverified')

    def rules(self):
        self.verify()
        return {'allowed_way_ids':list(self.allowed),'source_version':self.snapshot.source_version,
                'graph_version':self.graph_version}

    def inventory(self,rows,count):
        self.verify()
        if (type(count) is not int or not 1<=count<=MAX_EDGES or not isinstance(rows,list) or len(rows)!=count):
            raise surface.SurfaceRefused('surface_inventory_incomplete')
        observed={};blocked=set();points_seen=0
        for row in rows:
            if (not isinstance(row,dict) or set(row)!={'edge_key','osm_way_id','surface','geometry'}
                    or type(row['edge_key']) is not int or row['edge_key']%2 or row['edge_key'] in observed
                    or not surface._way_id(row['osm_way_id']) or not isinstance(row['surface'],str)
                    or not isinstance(row['geometry'],list) or not 2<=len(row['geometry'])<=MAX_POINTS):
                raise surface.SurfaceRefused('surface_inventory_contract')
            points_seen+=len(row['geometry'])
            if points_seen>MAX_POINTS:raise surface.SurfaceRefused('surface_inventory_limits')
            shape=_line([_point(p) for p in row['geometry']])
            if len(shape)<2:raise surface.SurfaceRefused('surface_edge_geometry_unverified')
            matches=[]
            for way,points in self.ways.items():
                starts = [i for i, point in enumerate(points) if point == shape[0]]
                ends = [i for i, point in enumerate(points) if point == shape[-1]]
                for start in starts:
                    for end in ends:
                        if start == end:
                            continue
                        part = points[start:end+1] if start < end else tuple(reversed(points[end:start+1]))
                        if _line(part) == shape:
                            matches.append((way, start, end))
            # Count exact source intervals, including multiple intervals on one
            # way. Repeated closing nodes must not select the first occurrence
            # implicitly, and ambiguous matches must still refuse.
            if len(matches) != 1 or matches[0][0] != row['osm_way_id']:
                raise surface.SurfaceRefused('surface_edge_association_unverified')
            if row['osm_way_id'] in self.allowed:
                source=self.snapshot._classify_way(row['osm_way_id'])
                if row['surface']!=source['expected_surface']:
                    raise surface.SurfaceRefused('surface_observation_mismatch')
            else:
                blocked.update((row['edge_key'],row['edge_key']^1))
            observed[row['edge_key']]=copy.deepcopy(row)
        if set(observed)!={2*i for i in range(count)}:
            raise surface.SurfaceRefused('surface_inventory_incomplete')
        self.verify()
        return observed,blocked,identity(rows)

    def validate_keys(self,inventory,keys,coords,intervals,*,require_paved=True):
        if type(require_paved) is not bool:
            raise surface.SurfaceRefused('surface_selection_contract')
        self.verify()
        for first,last,key in intervals:
            edge=inventory.get(key&~1)
            if edge is None:raise surface.SurfaceRefused('surface_traversal_unverified')
            geometry=edge['geometry'] if key%2==0 else list(reversed(edge['geometry']))
            _check_interval(geometry,coords[first:last+1])
        rows=[]
        for key in keys:
            edge=inventory.get(key&~1)
            if edge is None:raise surface.SurfaceRefused('surface_traversal_unverified')
            rows.append({'edge_key':key,'osm_way_id':edge['osm_way_id'],'surface':edge['surface']})
        if not require_paved:
            self.verify()
            return {'status':'MATCHED_EXACT_QUANTIZED_SOURCE_POLYLINE',
                'source_version':self.snapshot.source_version, 'graph_version':self.graph_version,
                'validator_version':self.snapshot.validator_version,'observations_identity':identity(rows),
                'surface_exclusion':'NOT_SELECTED','paving_verification':'UNVERIFIED',
                'surface_coverage':'UNVERIFIED','navigation_allowed':False,
                'import_receipt_identity':identity(dict(self.receipt))}
        result=surface.validate_observed_surfaces(self.snapshot,rows,
            source_version=self.snapshot.source_version,graph_version=self.graph_version,expected_graph_version=self.graph_version)
        self.verify()
        return {'status':'MATCHED_EXACT_QUANTIZED_SOURCE_POLYLINE','source_version':self.snapshot.source_version,
                'graph_version':self.graph_version,'validator_version':self.snapshot.validator_version,
                'observations_identity':result['observations_identity'],'surface_coverage':'UNVERIFIED',
                'navigation_allowed':False,'import_receipt_identity':identity(dict(self.receipt))}


def prepare_observed_import(jar,parent,source_bytes,registry):
    """Only fresh bounded synthetic/operator XML, never an existing graph directory.

    The receipt is operator-owned execution evidence, not a signed certificate.
    Nothing accepts it from a routing HTTP request.
    """
    from prototypes.graphhopper11.isolated_app import JAR_SHA256,build_manifest,digest,graph_files,version
    from prototypes.graphhopper11.import_provenance import bounded_process
    jar=Path(jar).resolve(strict=True)
    if digest(jar)!=JAR_SHA256:raise surface.SurfaceRefused('surface_import_artifact')
    if not isinstance(source_bytes,bytes) or len(source_bytes)>surface.MAX_SOURCE_BYTES:
        raise surface.SurfaceRefused('surface_source_limits')
    if not isinstance(registry,dict) or not set(registry)<={'cases','associations','crossing_inventory_case','camera_inventory_case','signal_inventory_case'}:
        raise surface.SurfaceRefused('surface_registry_contract')
    for key in ('crossing_inventory_case','camera_inventory_case','signal_inventory_case'):
        if key in registry and (not isinstance(registry[key],str) or not 1<=len(registry[key])<=80):
            raise surface.SurfaceRefused('surface_registry_contract')
    root=Path(tempfile.mkdtemp(prefix='gh11-surface-import-',dir=parent))
    source=root/'source.osm';source.write_bytes(source_bytes)
    snapshot=surface.load_source(source,digest(source));source_geometry(snapshot)
    config=root/'config.yml';graph=root/'graph'
    config.write_text(f'''graphhopper:
  datareader.file: {source}
  graph.location: {graph}
  graph.dataaccess.default_type: MMAP
  # Exact source-edge proof needs unsimplified stored geometry, not just responses.
  routing.way_point_max_distance: 0
  prepare.min_network_size: 0
  import.osm.ignored_highways: footway,construction,cycleway,path,steps
  graph.encoded_values: car_access,car_average_speed,road_access,max_speed,road_class,osm_way_id,surface,toll
  profiles:
    - name: car
      custom_model_files: [car.json]
      turn_costs:
        vehicle_types: [motorcar, motor_vehicle]
        u_turn_costs: 60
  profiles_ch: []
  profiles_lm: []
''')
    before=(digest(source),digest(config),digest(jar))
    java=shutil.which('java')
    if not java:raise surface.SurfaceRefused('surface_import_java_unavailable')
    run=bounded_process([java,'-Xmx512m','-XX:ActiveProcessorCount=1','-jar',str(jar),'import',str(config)],root,timeout=90)
    if run['reason'] is not None or run['returncode']!=0:
        raise surface.SurfaceRefused('surface_import_failed')
    if before!=(digest(source),digest(config),digest(jar)):
        raise surface.SurfaceRefused('surface_import_inputs_changed')
    log=root/'surface-import.log';log.write_bytes(run['output'])
    receipt={'schema':1,'import_observed':True,'returncode':0,'source_version':before[0],
        'graph_version':version(graph_files(graph)),'config_sha256':before[1],'engine_sha256':before[2],
        'builder_sha256':digest(__file__),'log_sha256':digest(log)}
    supplied=copy.deepcopy(registry);supplied['observed_surface_import']=receipt
    path=root/'registry.json';path.write_text(json.dumps(supplied))
    return build_manifest(jar=jar,graph=graph,source=source,config=config,registry=path)
