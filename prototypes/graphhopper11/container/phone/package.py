"""Assemble a clean local Docker context from enumerated source files, no VPS IO."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess


def selected(name):
    path = Path(name)
    if path.parts[:4] == ('prototypes', 'graphhopper11', 'container', 'phone'):
        return path.name in {'app.py', 'wsgi.py', 'healthcheck.py', 'setup.js'}
    if path.parts[:3] == ('prototypes', 'graphhopper11', 'container'):
        return name == 'prototypes/graphhopper11/container/healthcheck.py'
    if path.name.endswith('_test_server.py'):
        return False
    return (path.suffix == '.py' and (len(path.parts) == 1 or path.parts[0] == 'voyagr')
        or path.parts[0] == 'templates' and path.suffix == '.html'
        or path.parts[0] == 'static' and path.suffix in {'.js', '.css', '.json', '.svg', '.png', '.jpg', '.jpeg', '.webp', '.ico', '.woff', '.woff2', '.ttf', '.wasm', '.pv', '.ppn'}
        or path.parts[:2] == ('prototypes', 'graphhopper11') and path.suffix in {'.py', '.java', '.js', '.html'}
        or name in {'service-worker.js', 'manifest.json'})


def prepare(repository, output, wheels):
    repository, output, wheels = map(lambda p: Path(p).resolve(), (repository, output, wheels))
    if output.exists() or output.is_relative_to(repository):
        raise ValueError('phone_fresh_external_context_required')
    names = subprocess.check_output(['git', '-C', str(repository), 'ls-files', '-z']).decode().split('\0')
    names = sorted(name for name in names if name and selected(name))
    if 'prototypes/graphhopper11/container/phone/app.py' not in names:
        raise ValueError('phone_sources_must_be_enumerated')
    output.mkdir(parents=True)
    rows = {}
    for name in names:
        source = repository / name
        if source.is_symlink() or not source.resolve().is_relative_to(repository) or not source.is_file():
            raise ValueError('phone_source_path')
        target = output / 'app' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        rows[name] = hashlib.sha256(target.read_bytes()).hexdigest()
    (output / 'app' / 'package.json').write_text(json.dumps(rows, sort_keys=True))
    package = repository / 'prototypes/graphhopper11/container/phone'
    shutil.copyfile(package / 'Dockerfile', output / 'Dockerfile')
    shutil.copyfile(package / 'requirements.lock', output / 'requirements.lock')
    (output / 'wheels').mkdir()
    # pip --require-hashes independently validates every selected dependency.
    for source in wheels.glob('*.whl'):
        if source.is_symlink():
            raise ValueError('phone_wheel_path')
        shutil.copyfile(source, output / 'wheels' / source.name)
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--wheels', type=Path, required=True)
    args = parser.parse_args()
    rows = prepare(args.repository, args.output, args.wheels)
    print(json.dumps(dict(status='PREPARED_LOCAL_PHONE_CONTEXT', files=len(rows))))
