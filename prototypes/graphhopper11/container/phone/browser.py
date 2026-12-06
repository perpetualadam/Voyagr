"""LOCAL browser-to-private-socket acceptance relay; never a deployable gateway."""
import argparse
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import threading

from prototypes.graphhopper11.container.phone.local_docker import COMMAND, environment

RELAY = '''import base64,json,sys
from pathlib import Path
from prototypes.graphhopper11.container.healthcheck import UnixConnection
print(json.dumps({'password':Path('/run/secrets/gh11-password').read_text().strip()}),flush=True)
for line in sys.stdin:
 try:
  row=json.loads(line); c=UnixConnection('localhost',timeout=90)
  try:
   c.request(row['method'],row['path'],body=base64.b64decode(row['body']) or None,headers=row['headers'])
   r=c.getresponse(); data=r.read(32*1024*1024)
   print(json.dumps({'status':r.status,'headers':r.getheaders(),'body':base64.b64encode(data).decode()}),flush=True)
  finally:c.close()
 except Exception:
  print(json.dumps({'status':502,'headers':[],'body':''}),flush=True)
'''


def run(container, runner):
    relay=subprocess.Popen([*COMMAND,'exec','-i',container,'python','-u','-c',RELAY],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,env=environment())
    lock=threading.Lock()
    try:
        credential=json.loads(relay.stdout.readline())['password']
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*_args): pass
            def do_GET(self): self.forward()
            def do_POST(self): self.forward()
            def forward(self):
                size=int(self.headers.get('Content-Length','0'))
                if size>4096:
                    self.send_error(413);return
                headers={key:value for key,value in self.headers.items() if key.lower() not in {'connection','content-length','accept-encoding'}}
                row={'method':self.command,'path':self.path,'headers':headers,
                     'body':base64.b64encode(self.rfile.read(size)).decode()}
                with lock:
                    relay.stdin.write(json.dumps(row)+'\n');relay.stdin.flush()
                    response=json.loads(relay.stdout.readline())
                self.send_response(response['status'])
                for key,value in response['headers']:
                    if key.lower() not in {'connection','transfer-encoding','content-length'}:self.send_header(key,value)
                body=base64.b64decode(response['body'])
                self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            config={'origin':f'http://127.0.0.1:{server.server_port}','password':credential}
            result=subprocess.run(['node',str(runner)],input=json.dumps(config),capture_output=True,text=True,timeout=180)
            if result.returncode:
                raise RuntimeError(result.stderr[-2000:])
            return json.loads(result.stdout)
        finally:
            server.shutdown();server.server_close();thread.join(timeout=5)
    finally:
        relay.terminate();relay.communicate(timeout=10)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--container',required=True)
    parser.add_argument('--runner',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(run(args.container,args.runner),indent=2))
