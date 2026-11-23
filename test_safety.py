#!/usr/bin/env python3
"""Regression test — ยืนยันว่า:
  1. dev run (bare) หยุดก่อนอ่าน/เขียนไฟล์ ไม่เปลี่ยนเป็น demo อัตโนมัติ
  2. main() ใน demo mode วิ่งจบ offline ไม่ยิง network ไม่เขียน state โปรดักชัน
  3. production (YT_LIVE_PRODUCTION=1) ใช้ key จริงจาก .env
ใช้อัปเดต regressions ทุกครั้งที่แก้ collector logic.
"""
import os
import sys
import json
import tempfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "yt-live-daily.py")


def load(env):
    # Import with a completely isolated environment; never inherit credentials.
    with mock.patch.dict(os.environ, env, clear=True):
        import importlib.util
        spec = importlib.util.spec_from_file_location("yt_live_m", SRC)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m


def test_dev_blocked():
    """dev run บน repo โปรดักชัน + มี key ใน env → ต้องโดน guard ไม่ให้ใช้ key จริง"""
    try:
        load({"YOUTUBE_API_KEYS": "offline-test-placeholder"})
    except SystemExit as exc:
        assert "YT_LIVE_PRODUCTION=1" in str(exc)
    else:
        raise AssertionError("bare invocation must fail closed before demo/state IO")
    print("✓ bare dev invocation stops instead of enabling demo")


def test_prod_uses_real_keys():
    """production (YT_LIVE_PRODUCTION=1) ต้องใช้ key ที่ให้ไว้ ไม่แทนที่ (ต่างจาก dev)"""
    m = load({
        "YT_LIVE_PRODUCTION": "1",
        "YOUTUBE_API_KEYS": "offline-production-test-placeholder",
    })
    assert m.API_KEYS == ["offline-production-test-placeholder"], f"production แทนที่ key ผิด: {m.API_KEYS}"
    assert m.DEMO_MODE is False, "production ต้องไม่เปิด demo"
    print("✓ production ใช้ key ที่ให้ไว้ ไม่โดนแทนที่ ไม่เปิด demo")


def test_main_demo_offline():
    """main() ใน demo mode วิ่งจบ offline — เขียน tmp state/jsonl, ไม่แตะ network"""
    with tempfile.TemporaryDirectory() as d:
        env = {
            "STATE_FILE": os.path.join(d, "state.json"),
            "LIVE_JSONL": os.path.join(d, "live.jsonl"),
            "YT_DEMO_MODE": "1",
        }
        m = load(env)
        assert m.DEMO_MODE is True, "offline test must explicitly enable demo"
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network forbidden")), \
             mock.patch("subprocess.run", side_effect=AssertionError("helper forbidden")):
            m.main()
        assert os.path.exists(env["STATE_FILE"]), "main() did not write isolated state"
        assert os.path.exists(env["LIVE_JSONL"]), "main() did not write isolated JSONL"
        with open(env["LIVE_JSONL"]) as file:
            n = sum(1 for line in file if line.strip())
        print(f"✓ main() demo runs offline in temporary outputs (demo rows={n})")


if __name__ == "__main__":
    test_dev_blocked()
    test_prod_uses_real_keys()
    test_main_demo_offline()
    print("\nALL PASS ✅")