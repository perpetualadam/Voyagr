"""LOCAL ONLY: generated XML, disposable Docker directory, no VPS or real maps."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import tempfile
import time

from prototypes.graphhopper11.container.phone.local_docker import docker, ownership


def synthetic_source():
    # The proven generated camera fixture, with its separate unresolved record removed.
    return b'<osm version="0.6">\n<node id="1" lat="0" lon="0" /><node id="2" lat="0" lon="0.02" />\n<node id="3" lat="0" lon="0.01"><tag k="railway" v="level_crossing" /></node>\n<node id="4" lat="0.003" lon="0.01" /><node id="5" lat="0.004" lon="0.01" />\n<node id="6" lat="-0.002" lon="0.01" />\n<node id="7" lat="0.006" lon="0.01"><tag k="railway" v="crossing" /></node>\n<node id="8" lat="0.006" lon="0.009" /><node id="9" lat="0.006" lon="0.011" />\n<node id="10" lat="0.005" lon="0.01" /><node id="11" lat="0.007" lon="0.01" />\n<node id="21" lat="0.00001" lon="0" /><node id="22" lat="0.00001" lon="0.01" /><node id="23" lat="0.00001" lon="0.02" />\n<node id="30" lat="-0.001" lon="0.009" /><node id="31" lat="0" lon="0.01" /><node id="32" lat="0.001" lon="0.011" />\n<node id="51" lat="0" lon="0.004" /><node id="52" lat="0" lon="0.016" />\n      <node id="90" lat="0.00001" lon="0.01"><tag k="highway" v="speed_camera" /><tag k="direction" v="270" /></node>\n      <node id="93" lat="0.001" lon="0.01"><tag k="highway" v="traffic_signals" /></node>\n      <node id="94" lat="0.002" lon="0.01"><tag k="highway" v="traffic_signals" /></node>\n      <way id="10"><nd ref="1" /><nd ref="51" /><nd ref="3" /><nd ref="52" /><nd ref="2" /><tag k="highway" v="primary" /><tag k="surface" v="asphalt" /></way>\n<way id="11"><nd ref="1" /><nd ref="4" /><nd ref="2" /><tag k="highway" v="residential" /><tag k="surface" v="asphalt" /></way>\n<way id="12"><nd ref="4" /><nd ref="5" /><tag k="highway" v="residential" /><tag k="surface" v="asphalt" /></way>\n<way id="13"><nd ref="21" /><nd ref="22" /><nd ref="23" /><tag k="highway" v="primary" /><tag k="surface" v="asphalt" /></way>\n<way id="14"><nd ref="30" /><nd ref="31" /><nd ref="32" /><tag k="highway" v="residential" /><tag k="surface" v="asphalt" /><tag k="bridge" v="yes" /><tag k="layer" v="1" /></way>\n<way id="100"><nd ref="6" /><nd ref="3" /><nd ref="4" /><tag k="railway" v="rail" /></way>\n<way id="101"><nd ref="10" /><nd ref="7" /><nd ref="11" /><tag k="railway" v="rail" /></way>\n<way id="200"><nd ref="8" /><nd ref="7" /><nd ref="9" /><tag k="highway" v="footway" /></way>\n<relation id="500"><member type="node" ref="51" role="from" /><member type="node" ref="90" role="device" /><member type="node" ref="52" role="to" /><tag k="type" v="enforcement" /><tag k="enforcement" v="maxspeed" /></relation>\n      <relation id="501"><member type="node" ref="52" role="from" /><member type="node" ref="90" role="device" /><member type="node" ref="51" role="to" /><tag k="type" v="enforcement" /><tag k="enforcement" v="maxspeed" /></relation>\n      <relation id="502"><member type="node" ref="51" role="from" /><member type="node" ref="93" role="device" /><member type="node" ref="52" role="to" /><tag k="type" v="enforcement" /><tag k="enforcement" v="traffic_signals" /></relation>\n    </osm>'


REQUEST_CHECKS = '''import base64,hashlib,json
from pathlib import Path
from prototypes.graphhopper11.container.healthcheck import UnixConnection
secret=Path('/run/secrets/gh11-password').read_text().strip()
auth='Basic '+base64.b64encode(('prototype:'+secret).encode()).decode()
def call(method,path,body=None,authenticated=True,extra=None):
 c=UnixConnection('localhost',timeout=90)
 try:
  headers={'Authorization':auth} if authenticated else {}
  if body is not None:headers['Content-Type']='application/json'
  headers.update(extra or {})
  c.request(method,path,body=body if isinstance(body,str) else json.dumps(body) if body is not None else None,headers=headers)
  r=c.getresponse();return r.status,r.read(),dict(r.getheaders())
 finally:c.close()
def hashes():
 return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('/inputs').rglob('*') if p.is_file()}
before=hashes()
assert Path('/run/gh11/service.sock').stat().st_mode & 0o777 == 0o600
assert not Path('/app/prototypes/graphhopper11/uk_calculate_test_server.py').exists()
assert not Path('/app/prototypes/graphhopper11/container/phone/browser.py').exists()
try:
 Path('/app/.write-probe').write_text('refuse')
 raise AssertionError('code root writable')
except OSError:pass
assert call('GET','/',authenticated=False)[0]==401
assert call('GET','/static/js/modules/navigation/route-sharing.js',authenticated=False)[0]==401
assert call('GET','/api/prototype/regional/context',authenticated=False)[0]==401
status,html,headers=call('GET','/');assert status==200,(status,html[-100:])
assert b'calculateRoute' in html
assert headers['Cache-Control']=='private, no-store'
assert "connect-src 'self'" in headers['Content-Security-Policy']
assert not any(key.lower().startswith('access-control-') for key in headers)
assert call('GET','/api/cache-stats')[0]==404
assert call('GET','/api/me')[0]==404
assert call('GET','/__lab__/evidence')[0]==404
assert call('GET','/service-worker.js')[0]==404
assert call('OPTIONS','/api/route',extra={'Origin':'https://example.com'})[0]==403
assert call('GET','/',extra={'Host':'example.com'})[0]==403
assert call('GET','/',extra={'Host':'example.com','X-Forwarded-Host':'localhost','X-Forwarded-Proto':'https'})[0]==403
assert call('POST','/api/route','{}',extra={'Origin':'https://example.com'})[0]==403
assert call('POST','/api/route','x'*4097)[0]==413
assert call('POST','/api/route','{"start":"0,0","start":"1,1"}')[0]==422
status,raw,_=call('GET','/api/prototype/regional/context');assert status==200
scope=json.loads(raw);assert scope['region_scope']['source_scope']=='PINNED_OSM_SNAPSHOT_RECORDS_ONLY'
body={'start':'0.003,0.01','end':'0,0.02','avoid_caz':False,'avoidance_mode':'mandatory','avoidance_requirements':[{'category':'speed_cameras','enabled':True,'mode':'mandatory'}]}
status,raw,_=call('POST','/api/route',body);assert status==200,(status,raw)
first=json.loads(raw);assert first['navigation_allowed'] is False
for row in first['routes']:
 assert row['navigation_allowed'] is False and row['automatic_selection_allowed'] is False
 assert row['gh11_evidence']['forbidden_traversals']==0
 assert row['routing_context']['scope']=='PINNED_OSM_SNAPSHOT_RECORDS_ONLY'
 assert row['routing_context']['policy_version']==scope['versions']['policy_version']
status,raw,_=call('POST','/api/route',body);assert status==200
assert json.loads(raw)['routes'][0]['id']==first['routes'][0]['id']
body['end']='0,0'
status,raw,_=call('POST','/api/route',body);assert status==200,(status,raw)
assert json.loads(raw)['routes'][0]['id']!=first['routes'][0]['id']
body['end']='1,1';assert call('POST','/api/route',body)[0]==422
body['end']='0,0.02';body['avoid_unpaved']=True;assert call('POST','/api/route',body)[0]==422
assert before==hashes()
assert Path('/state/voyagr_web.db').is_file()
print(json.dumps({'status':'PASS_LOCAL_REGIONAL_PHONE_SOCKET','anonymous_http':401,'route_http':200,'refusal_http':422,'graph_and_receipts_unchanged':True,'navigation_allowed':False,'production_migration':'NO_GO'}))
'''


def run(image, jar, workspace, *, keep=False):
    image = json.loads(docker(['image', 'inspect', image]))[0]['Id']
    root = Path(tempfile.mkdtemp(prefix='gh11-phone-smoke-', dir=workspace))
    inputs, runtime = root / 'inputs', root / 'run'
    inputs.mkdir(); runtime.mkdir()
    shutil.copyfile(jar, inputs / 'gh.jar')
    (inputs / 'synthetic.osm').write_bytes(synthetic_source())
    (root / 'secret').write_text(secrets.token_hex(32) + '\n')
    name = root.name
    started = False
    success = False
    try:
        ownership(image, root)
        common = ['--pull=never', '--network=none', '--read-only', '--user=10001:10001',
                  '--cap-drop=ALL', '--security-opt=no-new-privileges', '--memory=1g', '--memory-swap=1g',
                  '--cpus=1', '--pids-limit=128', '--tmpfs=/tmp:rw,nosuid,nodev,size=256m,uid=10001,gid=10001,mode=0700']
        prepare = '''import json,time
from pathlib import Path
from prototypes.graphhopper11.surface_routing import prepare_observed_import
manifest=prepare_observed_import('/inputs/gh.jar','/inputs',Path('/inputs/synthetic.osm').read_bytes(),{'cases':[{'id':'seed','points':[[0,0],[0,0.02]],'observe_source':True,'max_snap_distance_m':1}]})
Path('/inputs/manifest.json').write_text(json.dumps(manifest))
now=int(time.time())
Path('/inputs/region.json').write_text(json.dumps({'bounds':[-.01,-.01,.03,.02],'observed_at_epoch':now,'valid_until_epoch':now+3600}))
'''
        docker(['run', '--rm', '-i', *common, '--workdir=/tmp', '--mount', f'type=bind,src={inputs},dst=/inputs',
                '--entrypoint=python', image, '-'], code=prepare, timeout=120)
        ownership(image, root, freeze=True)
        docker(['run', '-d', '--name', name, '--init', *common,
                '--env=VOYAGR_TRUST_PROXY=1',  # Serving entrypoint must override this inherited flag.
                '--tmpfs=/state:rw,nosuid,nodev,size=64m,uid=10001,gid=10001,mode=0700',
                '--mount', f'type=bind,src={inputs},dst=/inputs,readonly',
                '--mount', f'type=bind,src={runtime},dst=/run/gh11',
                '--mount', f'type=bind,src={root/"secret"},dst=/run/secrets/gh11-password,readonly', image])
        started = True
        for attempt in range(50):
            try:
                docker(['exec', name, 'python', '-m', 'prototypes.graphhopper11.container.phone.healthcheck'], timeout=7)
                break
            except RuntimeError:
                if attempt == 49:
                    raise RuntimeError('phone_not_ready: ' + docker(['logs', '--tail=30', name]))
                time.sleep(.25)
        inspection = json.loads(docker(['inspect', name]))[0]
        assert inspection['HostConfig']['NetworkMode'] == 'none'
        assert inspection['HostConfig']['ReadonlyRootfs'] is True
        assert not inspection['HostConfig']['PortBindings']
        assert inspection['Config']['User'] == '10001:10001'
        assert inspection['HostConfig']['Memory'] == 1024**3
        assert inspection['HostConfig']['MemorySwap'] == 1024**3
        assert inspection['HostConfig']['NanoCpus'] == 10**9
        assert inspection['HostConfig']['PidsLimit'] == 128
        assert inspection['HostConfig']['CapDrop'] == ['ALL']
        assert 'no-new-privileges' in inspection['HostConfig']['SecurityOpt']
        result = json.loads(docker(['exec', '-i', name, 'python', '-'], code=REQUEST_CHECKS, timeout=120))
        result.update(image_id=image, directory=str(root), container=name)
        if keep:
            (Path(workspace) / 'phone-running.json').write_text(json.dumps(result, indent=2))
        success = True
        return result
    finally:
        if started and (not keep or not success):
            docker(['stop', '--time=10', name], timeout=30)
            docker(['rm', name])
        # Retain synthetic artifacts and private secret with their serving UID;
        # cleanup is deliberately explicit, never a recursive host deletion.


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', required=True)
    parser.add_argument('--jar', type=Path, required=True)
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--keep', action='store_true')
    args = parser.parse_args()
    print(json.dumps(run(args.image, args.jar, args.workspace, keep=args.keep), indent=2))
