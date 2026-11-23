import contextlib
from copy import deepcopy
import importlib.util
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

spec = importlib.util.spec_from_file_location("cleanup_demo", Path(__file__).with_name("cleanup_demo.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def row(ts="2026-11-23 21:15:00", **updates):
    value = {"ts": ts, "video_id": "realVideo01", "title": "Real title", "viewers": 12000,
             "actual_start": "2026-11-23T11:52:04Z", "channel": "News", "url": "https://example.test/video"}
    value.update(updates)
    return value


def encoded(value, ending=b"\n"):
    return json.dumps(value, ensure_ascii=False).encode() + ending


class CleanupTests(unittest.TestCase):
    def test_signature_preserves_real_200_300_and_near_matches(self):
        self.assertTrue(m.demo_record(row(title="demo live 2", viewers=200, actual_start="2026-08-07T00:00:00Z")))
        self.assertTrue(m.demo_record(row(title="demo live 3", viewers=300, actual_start="2026-08-07T00:00:00+00:00")))
        self.assertFalse(m.demo_record(row(viewers=200)))
        self.assertFalse(m.demo_record(row(title="demo live 2", viewers=200)))
        self.assertFalse(m.demo_record(row(title="Real title", viewers=300, actual_start="2026-08-07T00:00:00Z")))
        self.assertFalse(m.demo_record(row(title="demo live 2", viewers="200", actual_start="2026-08-07T00:00:00Z")))

    def test_filter_is_byte_exact_for_all_other_lines(self):
        genuine = b' {"video_id":"realVideo01", "viewers":200} \r\n'
        invalid = b"not-json\n\xffinvalid\n\n"
        fake = encoded(row(title="demo live 2", viewers=200, actual_start="2026-08-07T00:00:00Z"))
        last = encoded(row(viewers=300), ending=b"")
        result = m.scan_data(genuine + fake + invalid + last)
        self.assertEqual(result["clean"], genuine + invalid + last)
        self.assertEqual(result["quarantine"], fake)
        self.assertEqual(result["removed_rows"], 1)
        self.assertEqual(result["invalid_lines_preserved"], 2)

    def test_repair_same_start_latest_and_preserve_high_peak_and_private_state(self):
        raw = b"".join([encoded(row("2026-11-23 21:05:00", viewers=15348)),
                         encoded(row("2026-11-23 21:10:00", viewers=15852)),
                         encoded(row("2026-11-23 21:15:00", title="demo live 2", viewers=200,
                                     actual_start="2026-08-07T00:00:00Z"))])
        state = {"streams": {"realVideo01": {"title": "Real title", "actual_start": "2026-11-23T11:52:04Z",
                  "first_seen": "2026-11-23 19:05:00", "samples": [15000, 200], "peak_viewers": 16835,
                  "last_viewers": 200, "last_seen": "2026-11-23 21:15:00", "ended": True,
                  "ended_confirmed": True, "end_time": "2026-11-23 21:15:00", "missed": 6}},
                 "_key_health": {"never_print_secret": {"calls": 1}}, "last_daily_summary": "2026-11-23"}
        original = deepcopy(state)
        recovered, changes, unresolved = m.recover_state(state, m.scan_data(raw), m.instant("2026-11-23T21:20:00+07:00"))
        entry = recovered["streams"]["realVideo01"]
        self.assertEqual(entry["peak_viewers"], 16835)
        self.assertEqual(entry["last_viewers"], 15852)
        self.assertEqual(entry["samples"], [15348, 15852])
        self.assertEqual(entry["first_seen"], "2026-11-23 19:05:00")
        self.assertFalse(entry["ended"])
        self.assertNotIn("ended_confirmed", entry)
        self.assertEqual(recovered["_key_health"], original["_key_health"])
        self.assertEqual(state, original)
        self.assertFalse(unresolved)
        self.assertNotIn("never_print_secret", json.dumps(changes))

    def test_historical_ended_preserved_and_recent_fake_end_reenabled(self):
        raw = encoded(row("2026-11-23 10:00:00", video_id="oldReal0001")) + encoded(row())
        old = {"ended": True, "ended_confirmed": True, "end_time": "2026-11-23 10:00:00"}
        state = {"streams": {"oldReal0001": dict(old), "realVideo01": dict(old), "demo02": {"title": "demo live 2"}}}
        recovered, changes, _ = m.recover_state(state, m.scan_data(raw), m.instant("2026-11-23T21:20:00+07:00"))
        self.assertEqual(recovered["streams"]["oldReal0001"], old)
        self.assertFalse(recovered["streams"]["realVideo01"]["ended"])
        self.assertNotIn("demo02", recovered["streams"])

    def test_latest_actual_start_group_and_duplicate_timestamp_are_not_added(self):
        raw = b"".join([encoded(row("2026-11-22 10:00:00", viewers=20000, actual_start="2026-11-22T01:00:00Z")),
                         encoded(row("2026-11-23 21:10:00", viewers=240)),
                         encoded(row("2026-11-23 21:10:00", viewers=250)),
                         encoded(row("2026-11-23 21:15:00", title="demo live 3", viewers=300,
                                     actual_start="2026-08-07T00:00:00Z"))])
        state = {"streams": {"realVideo01": {"title": "demo live 3", "peak_viewers": 300}}}
        recovered, _, _ = m.recover_state(state, m.scan_data(raw), m.instant("2026-11-23T21:20:00+07:00"))
        self.assertEqual(recovered["streams"]["realVideo01"]["samples"], [250])
        self.assertEqual(recovered["streams"]["realVideo01"]["peak_viewers"], 250)

    def test_configurable_revalidation_window_only_changes_poll_eligibility(self):
        raw = encoded(row("2026-11-23 10:00:00"))
        state = {"streams": {"realVideo01": {"ended": True, "ended_confirmed": True,
                                             "last_viewers": 12000, "last_seen": "2026-11-23 10:00:00"}}}
        now = m.instant("2026-11-23T21:20:00+07:00")
        two, _, _ = m.recover_state(state, m.scan_data(raw), now, recent_hours=2)
        day, _, _ = m.recover_state(state, m.scan_data(raw), now, recent_hours=24)
        self.assertTrue(two["streams"]["realVideo01"]["ended"])
        self.assertFalse(day["streams"]["realVideo01"]["ended"])
        self.assertEqual(day["streams"]["realVideo01"]["last_seen"], "2026-11-23 10:00:00")
        self.assertEqual(day["streams"]["realVideo01"]["last_viewers"], 12000)

    def test_apply_preserves_inode_backups_guards_and_never_logs_private_fields(self):
        with tempfile.TemporaryDirectory() as name:
            p = Path(name)
            jsonl, state, plan_path = p / "data.jsonl", p / "state.json", p / "plan.json"
            real = encoded(row(viewers=200), ending=b"\r\n")
            fake = encoded(row(title="demo live 3", viewers=300, actual_start="2026-08-07T00:00:00Z"))
            jsonl.write_bytes(real + fake)
            private_state = {"streams": {"realVideo01": {"title": "Real title", "peak_viewers": 300}},
                             "_key_health": {"never_print_secret": {"calls": 1}}}
            state_bytes = json.dumps(private_state).encode()
            state.write_bytes(state_bytes)
            inodes = jsonl.stat().st_ino, state.stat().st_ino
            args = SimpleNamespace(jsonl=str(jsonl), state=str(state), expected_plan=None,
                                   now="2026-11-23T21:20:00+07:00", apply=False, plan_out=str(plan_path),
                                   backup_dir=str(p / "backup"))
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                m.execute(args)
            self.assertEqual(jsonl.read_bytes(), real + fake)
            self.assertEqual(state.read_bytes(), state_bytes)
            self.assertNotIn("never_print_secret", output.getvalue())
            args.apply, args.expected_plan = True, str(plan_path)
            with contextlib.redirect_stdout(output):
                m.execute(args)
            self.assertEqual(jsonl.read_bytes(), real)
            self.assertEqual((jsonl.stat().st_ino, state.stat().st_ino), inodes)
            self.assertEqual((p / "backup/demo-quarantine.jsonl").read_bytes(), fake)
            self.assertEqual((p / "backup/state.before.json").read_bytes(), state_bytes)
            self.assertNotIn("never_print_secret", output.getvalue())
            with self.assertRaisesRegex(RuntimeError, "expected hashes"):
                m.execute(args)


if __name__ == "__main__":
    unittest.main()
