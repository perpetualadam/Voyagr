"""Explicit lifetime for a separate optimized registered-country preview."""
from contextlib import contextmanager
import os
from pathlib import Path
import re
import stat

from prototypes.graphhopper11.compiled_runner import CompiledRunner
from prototypes.graphhopper11.isolated_app import (
    BROWSER_ASSETS, COMPILER, RUNNER, SETTINGS_SOURCES, VIEWER_FILES,
    Refused, build_manifest, create_app,
)
from prototypes.graphhopper11.request_identity import metadata


def require_readonly_inputs(paths):
    files = [paths[name] for name in ('jar', 'config', 'source', 'registry')]
    files += [RUNNER, COMPILER, Path(__file__)]
    files += [Path(__file__).with_name(name + '.py') for name in (
        'isolated_app', 'country_camera_bridge', 'country_camera_pilot',
        'camera_association', 'request_identity', 'compiled_runner')]
    files += list(SETTINGS_SOURCES.values()) + list(BROWSER_ASSETS.values()) + list(VIEWER_FILES.values())
    watched = metadata(files, [paths['graph']])
    if any(not (os.statvfs(path).f_flag & os.ST_RDONLY) for path in watched):
        raise Refused('optimized_viewer_readonly_inputs_required')


def read_password(path):
    path = Path(path)
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o400):
        raise Refused('optimized_viewer_secret_permissions')
    password = path.read_text().strip()
    if re.fullmatch(r'[0-9a-f]{64}', password) is None:
        raise Refused('optimized_viewer_secret_format')
    return password


@contextmanager
def open_app(*, jar, graph, config, source, registry, expected, password):
    """Caller owns this worker lifetime; close bytecode on failure or shutdown.

    No listener starts here. No source fallback or cached route evidence exists.
    Inputs and relevant runtime code must be mounted read-only before compiling.
    """
    paths = dict(jar=jar, graph=graph, config=config, source=source, registry=registry)
    require_readonly_inputs(paths)
    manifest = build_manifest(**paths)
    with CompiledRunner(jar) as runner:
        app = create_app(manifest, password=password, country_expected=expected,
                         isolated_country=True, country_compiled_runner=runner,
                         country_request_identity_scope=True, country_batch_routes=True)
        yield app
