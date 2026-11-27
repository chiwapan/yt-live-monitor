import os
import tempfile
import unittest
from pathlib import Path

from web.mtime_cache import MtimeCache


class MtimeCacheTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.source = Path(self.tempdir.name) / "live_data.jsonl"
        self.source.write_text("first\n", encoding="utf-8")
        self.cache = MtimeCache()

    def tearDown(self):
        self.tempdir.cleanup()

    def test_reuses_builder_result_while_source_mtime_is_unchanged(self):
        calls = []
        builder = lambda: calls.append("build") or {"value": 1}

        first = self.cache.get(self.source, builder)
        second = self.cache.get(self.source, builder)

        self.assertEqual(first, {"value": 1})
        self.assertIs(second, first)
        self.assertEqual(calls, ["build"])

    def test_rebuilds_when_source_mtime_changes(self):
        calls = []
        builder = lambda: calls.append("build") or len(calls)
        self.cache.get(self.source, builder)
        old = self.source.stat().st_mtime_ns
        os.utime(self.source, ns=(old + 2_000_000_000, old + 2_000_000_000))

        refreshed = self.cache.get(self.source, builder)

        self.assertEqual(refreshed, 2)
        self.assertEqual(calls, ["build", "build"])

    def test_does_not_cache_a_result_if_source_changes_during_build(self):
        calls = []

        def builder():
            calls.append("build")
            old = self.source.stat().st_mtime_ns
            os.utime(self.source, ns=(old + 2_000_000_000, old + 2_000_000_000))
            return len(calls)

        self.assertEqual(self.cache.get(self.source, builder), 1)
        self.assertEqual(self.cache.get(self.source, lambda: calls.append("build-again") or 2), 2)
        self.assertEqual(calls, ["build", "build-again"])

    def test_missing_source_raises_file_not_found(self):
        missing = Path(self.tempdir.name) / "missing.jsonl"
        with self.assertRaises(FileNotFoundError):
            self.cache.get(missing, lambda: None)


if __name__ == "__main__":
    unittest.main()
