"""Explicit ephemeral Java bytecode reuse; never graph or route-evidence caching."""
import os
from pathlib import Path
import shutil
import stat
import tempfile
import time

from prototypes.graphhopper11.import_provenance import bounded_process
from prototypes.graphhopper11.isolated_app import JAR_SHA256, RUNNER, Refused, digest, version


class CompiledRunner:
    """Compile the current pinned-source runner once in a process-private directory.

    Instances are trusted-factory inputs only. Each command verifies source, jar,
    runtime executable and the exact bytecode set. There is no source fallback.
    """
    def __init__(self, jar, *, java='java'):
        preparation_started = time.perf_counter()
        self._scratch = tempfile.TemporaryDirectory(prefix='gh11-compiled-runner-')
        self.closed = False
        self.compilation_s = 0.0
        try:
            self.jar = Path(jar).resolve(strict=True)
            self.java = Path(shutil.which(java) or java).resolve(strict=True)
            self.classes = Path(self._scratch.name) / 'classes'
            self.classes.mkdir(mode=0o700)
            self._inputs = dict(jar=digest(self.jar), source=digest(RUNNER),
                                module=digest(__file__), java=digest(self.java))
            if self._inputs['jar'] != JAR_SHA256:
                raise Refused('compiled_runner_artifact_mismatch')
            before = time.perf_counter()
            result = bounded_process([
                str(self.java), '-Xmx512m', '-XX:ActiveProcessorCount=1',
                '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-source', '17', '-target', '17', '-proc:none', '--class-path', str(self.jar),
                '-d', str(self.classes), str(RUNNER)], self._scratch.name, timeout=120)
            self.compilation_s = time.perf_counter() - before
            if result['reason'] is not None or result['returncode'] != 0:
                raise Refused('compiled_runner_compile_failed')
            files = self._inventory(seal=True)
            self._metadata = dict(inputs=self._inputs, files=files, classes=str(self.classes),
                                  java=str(self.java), jar=str(self.jar), release=17)
            self._seal = version(self._metadata)
            self.verify()
            self.preparation_s = time.perf_counter() - preparation_started
        except BaseException:
            self.close()
            raise

    def _inventory(self, *, seal=False):
        if self.classes.is_symlink() or not self.classes.is_dir():
            raise Refused('compiled_runner_classes_missing')
        files = {}
        total = 0
        for path in self.classes.iterdir():
            if (path.is_symlink() or not path.is_file() or
                    not path.name.startswith('ReadOnlyRouteRegression') or path.suffix != '.class'):
                raise Refused('compiled_runner_unexpected_file')
            info = path.stat()
            total += info.st_size
            if len(files) >= 256 or total > 4 * 1024 * 1024 or info.st_size < 8:
                raise Refused('compiled_runner_bytecode_budget')
            with path.open('rb') as stream:
                header = stream.read(8)
            if header[:4] != b'\xca\xfe\xba\xbe' or int.from_bytes(header[6:8], 'big') != 61:
                raise Refused('compiled_runner_class_version')
            if seal:
                path.chmod(0o400)
            elif stat.S_IMODE(info.st_mode) != 0o400:
                raise Refused('compiled_runner_permissions_changed')
            files[path.name] = dict(size=info.st_size, sha256=digest(path))
        if 'ReadOnlyRouteRegression.class' not in files:
            raise Refused('compiled_runner_main_class_missing')
        return files

    @property
    def identity(self):
        return self._seal

    def verify(self):
        if self.closed:
            raise Refused('compiled_runner_closed')
        if (version(self._metadata) != self._seal or str(self.classes) != self._metadata['classes'] or
                str(self.java) != self._metadata['java'] or str(self.jar) != self._metadata['jar'] or
                self._inventory() != self._metadata['files'] or
                dict(jar=digest(self.jar), source=digest(RUNNER), module=digest(__file__),
                     java=digest(self.java)) != self._metadata['inputs']):
            raise Refused('compiled_runner_changed')

    def command(self, java, heap_mb, jar, config, graph, fixture):
        self.verify()
        executable = Path(shutil.which(java) or java).resolve(strict=True)
        if executable != self.java or Path(jar).resolve(strict=True) != self.jar:
            raise Refused('compiled_runner_transport_mismatch')
        if type(heap_mb) is not int or heap_mb not in (512, 1024, 2048, 4096):
            raise Refused('compiled_runner_heap')
        return [str(self.java), f'-Xmx{heap_mb}m', '-XX:ActiveProcessorCount=1', '--class-path',
                os.pathsep.join((str(self.classes), str(self.jar))), 'ReadOnlyRouteRegression',
                str(config), str(graph), str(fixture)]

    def close(self):
        if not self.closed:
            self.closed = True
            self._scratch.cleanup()

    def __enter__(self):
        self.verify()
        return self

    def __exit__(self, *_exc):
        self.close()
