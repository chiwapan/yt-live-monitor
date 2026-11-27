"""Small in-process cache invalidated by a source file's nanosecond mtime."""

import os
import threading


class MtimeCache:
    def __init__(self):
        self._lock = threading.Lock()
        self._path = None
        self._mtime_ns = None
        self._value = None

    def get(self, path, builder):
        path = os.fspath(path)
        with self._lock:
            before = os.stat(path).st_mtime_ns
            if self._path == path and self._mtime_ns == before and self._value is not None:
                return self._value

            value = builder()
            after = os.stat(path).st_mtime_ns
            if before == after:
                self._path = path
                self._mtime_ns = after
                self._value = value
            else:
                # The file changed during the build; return this result to the
                # current caller, but force the next request to rebuild.
                self._path = None
                self._mtime_ns = None
                self._value = None
            return value
