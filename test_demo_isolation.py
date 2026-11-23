"""Offline regressions for the production/demo storage boundary.

Execute candidate source with an empty environment, fake keys, network blocked,
and file-content access restricted to a fresh temporary directory.
"""
import builtins
import contextlib
from datetime import datetime
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import types
import unittest
from unittest import mock
import urllib.request

TARGET = Path(__file__).with_name("yt-live-daily.py")
SOURCE = TARGET.read_text()
FAKE_KEY = "offline-test-placeholder"


class DemoIsolationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.opens = []
        self.real_open = builtins.open
        self.env = {
            "YT_DEMO_MODE": "1",
            "STATE_FILE": str(self.root / "state.json"),
            "LIVE_JSONL": str(self.root / "live.jsonl"),
            "YOUTUBE_API_KEYS": FAKE_KEY,
            "YT_SHEET_ID": "fake-sheet-that-must-never-be-used",
        }

    def guarded_open(self, path, *args, **kwargs):
        real = Path(path).resolve()
        self.assertTrue(real.is_relative_to(self.root), "unexpected file content access")
        self.opens.append(real)
        return self.real_open(path, *args, **kwargs)

    @contextlib.contextmanager
    def isolated(self, env):
        with mock.patch.dict(os.environ, env, clear=True), \
             mock.patch("builtins.open", self.guarded_open), \
             mock.patch("urllib.request.urlopen", side_effect=AssertionError("network forbidden")), \
             mock.patch("socket.socket", side_effect=AssertionError("network forbidden")), \
             mock.patch("subprocess.run", side_effect=AssertionError("subprocess forbidden")), \
             contextlib.redirect_stdout(io.StringIO()):
            yield

    def load(self, env, module_path=None):
        module = types.ModuleType("collector_under_test")
        module.__file__ = str(module_path or TARGET)
        with self.isolated(env):
            exec(compile(SOURCE, str(TARGET), "exec"), module.__dict__)
        return module

    def test_legacy_bare_wrapper_fails_before_io(self):
        with self.assertRaises(SystemExit):
            self.load({"YOUTUBE_API_KEYS": FAKE_KEY})
        self.assertEqual(self.opens, [])

    def test_explicit_demo_without_output_paths_fails_before_io(self):
        with self.assertRaises(RuntimeError):
            self.load({"YT_DEMO_MODE": "1", "YOUTUBE_API_KEYS": FAKE_KEY})
        self.assertEqual(self.opens, [])

    def test_production_plus_demo_rejected(self):
        with self.assertRaises(SystemExit):
            self.load(dict(self.env, YT_LIVE_PRODUCTION="1"))
        self.assertEqual(self.opens, [])

    def test_production_import_preserves_real_mode_without_io(self):
        module = self.load({"YT_LIVE_PRODUCTION": "1", "YOUTUBE_API_KEYS": FAKE_KEY})
        self.assertFalse(module.DEMO_MODE)
        self.assertEqual(module.API_KEYS, [FAKE_KEY])
        self.assertEqual(self.opens, [])

    def test_only_one_isolated_output_is_insufficient(self):
        for variable in ("STATE_FILE", "LIVE_JSONL"):
            env = dict(self.env)
            env.pop(variable)
            with self.subTest(missing=variable), self.assertRaises(RuntimeError):
                self.load(env)
        self.assertEqual(self.opens, [])

    def test_demo_cannot_use_known_production_path(self):
        for variable in ("STATE_FILE", "LIVE_JSONL", "KEY_HEALTH_FILE"):
            env = dict(self.env)
            env[variable] = "/opt/data/projects/yt-live-monitor/" + variable + ".json"
            with self.subTest(variable=variable), self.assertRaises(RuntimeError):
                self.load(env)
        self.assertEqual(self.opens, [])

    def test_demo_rejects_symlink_outside_isolation(self):
        linked = self.root / "state.json"
        linked.symlink_to("/opt/data/projects/yt-live-monitor/yt-live-daily-state.json")
        with self.assertRaises(RuntimeError):
            self.load(self.env)
        self.assertEqual(self.opens, [])

    def test_demo_rejects_hardlink_to_source_default_storage(self):
        source_dir = self.root / "production-source"
        source_dir.mkdir()
        protected = source_dir / "yt-live-daily-state.json"
        protected.write_text('{"sentinel": true}')
        linked = self.root / "state.json"
        os.link(protected, linked)
        with self.assertRaises(RuntimeError):
            self.load(self.env, module_path=source_dir / "collector.py")
        self.assertEqual(self.opens, [])
        self.assertEqual(protected.read_text(), '{"sentinel": true}')

    def test_isolated_demo_main_runs_without_network_or_helpers(self):
        module = self.load(self.env)
        with self.isolated(self.env):
            module.main()
        self.assertEqual(module.API_KEYS, ["YT_LIVE_TEST_KEY_ONLY"])
        self.assertEqual(module.SHEET_ID, "")
        state = json.loads((self.root / "state.json").read_text())
        rows = [json.loads(line) for line in (self.root / "live.jsonl").read_text().splitlines()]
        self.assertTrue(state["streams"])
        self.assertTrue(rows)
        self.assertTrue(all(row["title"].startswith("demo live") for row in rows))
        self.assertNotIn(FAKE_KEY, json.dumps(state))
        self.assertEqual(Path(module.KEY_HEALTH_FILE).parent, self.root)

    def test_reassigned_state_blocked_before_reads_writes_or_health_cache(self):
        module = self.load(self.env)
        module.STATE_FILE = "/opt/data/projects/yt-live-monitor/yt-live-daily-state.json"
        module._HEALTH_CACHE = {"cached": True}
        with self.isolated(self.env):
            for call in (module.load_state, module._load_health, lambda: module.save_state({})):
                with self.subTest(call=call), self.assertRaises(RuntimeError):
                    call()
        self.assertEqual(self.opens, [])

    def test_reassigned_jsonl_blocked_before_lock_file_creation(self):
        module = self.load(self.env)
        module.JSONL_FILE = "/data/live_data.jsonl"
        with self.isolated(self.env), self.assertRaises(RuntimeError):
            module.append_local_jsonl([], datetime.now(module.ICT))
        self.assertEqual(self.opens, [])

    def test_sheets_stay_blocked_even_if_id_reassigned(self):
        module = self.load(self.env)
        module.SHEET_ID = "fake-sheet-id-reassigned"
        with self.isolated(self.env):
            module.sheets_append("Raw", [[1]])
            module.sheets_update("Raw", "A1", [[1]])
            module.sheets_sort_by_start_time("Raw")
            module.setup_sheet_tabs()
        self.assertEqual(self.opens, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
