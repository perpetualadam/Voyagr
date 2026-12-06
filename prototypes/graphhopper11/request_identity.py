"""Request-local duplicate hashing guard; full hashes at both boundaries."""
import os
from pathlib import Path
import stat

from prototypes.graphhopper11.isolated_app import Refused


def metadata(files, trees, *, limit=4096):
    """No atime: reads may update it. Include ctime to catch restored mtime/bytes."""
    rows = {}
    def visit(path, descend=False):
        path = Path(path)
        key = str(path)
        if key in rows:
            return
        if len(rows) >= limit:
            raise Refused('request_identity_inventory_budget')
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
            raise Refused('request_identity_file_type')
        rows[key] = (info.st_dev, info.st_ino, info.st_mode, info.st_size,
                     info.st_mtime_ns, info.st_ctime_ns, info.st_nlink)
        if descend and stat.S_ISDIR(info.st_mode):
            with os.scandir(path) as entries:
                for entry in entries:
                    visit(Path(entry.path), True)
    try:
        for tree in trees:
            visit(tree, True)
        for path in files:
            visit(path)
    except OSError:
        raise Refused('request_identity_changed') from None
    return rows


class RequestIdentity:
    """One owner/context only. This is never a route or cross-request cache."""
    def __init__(self, full_verify, read_metadata, read_memory):
        self.full_verify = full_verify
        self.read_metadata = read_metadata
        self.read_memory = read_memory
        self.active = False

    def start(self):
        if self.active:
            raise Refused('request_identity_already_active')
        before, memory = self.read_metadata(), self.read_memory()
        self.full_verify()
        if before != self.read_metadata() or memory != self.read_memory():
            raise Refused('request_identity_changed')
        self._metadata, self._memory = before, memory
        self.active = True

    def check(self):
        if not self.active:
            raise Refused('request_identity_closed')
        if self._memory != self.read_memory() or self._metadata != self.read_metadata():
            raise Refused('request_identity_changed')

    def finish(self):
        try:
            # The final full check runs even when metadata already reveals change.
            try:
                self.check()
            finally:
                self.full_verify()
            self.check()
        finally:
            self.active = False
