"""Local managed socket only: these test tools must never select a remote daemon."""
import os
import subprocess

COMMAND = ['docker', '--host=unix:///var/run/docker.sock']


def environment():
    return {key:value for key,value in os.environ.items() if key not in {
        'DOCKER_HOST','DOCKER_CONTEXT','DOCKER_TLS','DOCKER_TLS_VERIFY','DOCKER_CERT_PATH'}}


def docker(args, *, code=None, timeout=90):
    result=subprocess.run([*COMMAND,*args],input=code,capture_output=True,text=True,
                          timeout=timeout,env=environment())
    if result.returncode:
        raise RuntimeError('local_phone_container_command_failed: '+result.stderr[-4000:])
    return result.stdout


def ownership(image, root, *, freeze=False):
    # Only the fresh local smoke directory is mounted; no production or owner data.
    program='''import os
from pathlib import Path
root=Path('/stage')
for path in [root,*root.rglob('*')]:
 os.chown(path,10001,10001,follow_symlinks=False)
 if path.is_dir():os.chmod(path,0o700)
 elif path.is_file():os.chmod(path,0o600)
'''
    if freeze:
        program+='''
for path in (root/'inputs').rglob('*'):
 os.chmod(path,0o500 if path.is_dir() else 0o400)
os.chmod(root/'inputs',0o500)
os.chmod(root/'secret',0o400)
'''
    docker(['run','--rm','--pull=never','-i','--network=none','--read-only','--user=0:0',
            '--cap-drop=ALL','--cap-add=CHOWN','--cap-add=DAC_OVERRIDE','--cap-add=FOWNER',
            '--security-opt=no-new-privileges','--mount',f'type=bind,src={root},dst=/stage',
            '--entrypoint=python',image,'-'],code=program)
