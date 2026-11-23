#!/usr/bin/env python3
"""Quarantine exact collector demo records and repair bounded shared state.

Does not call APIs or read environment variables. Stop all state writers before
dry-run/apply. JSONL writes use the collector's .lock and preserve its inode.
"""
import argparse
from collections import deque
from datetime import datetime, timedelta, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re

ICT = timezone(timedelta(hours=7))
DEMO_START = "2026-08-07T00:00:00+00:00"
DEMO_TITLE = re.compile(r"demo live ([123])\Z")
DEMO_ID = re.compile(r"demo\d+\Z")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def instant(value):
    if not isinstance(value, str):
        return None
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if result.tzinfo is None:
            result = result.replace(tzinfo=ICT)
        return result
    except ValueError:
        return None


def normal_start(value):
    if not isinstance(value, str):
        return ""
    result = instant(value)
    return result.astimezone(timezone.utc).isoformat() if result else value


def demo_record(record):
    """Match generator fingerprint; real counts of 200/300 remain untouched."""
    if not isinstance(record, dict):
        return False
    match = DEMO_TITLE.fullmatch(str(record.get("title", "")))
    return bool(match and type(record.get("viewers")) is int
                and record["viewers"] == int(match[1]) * 100
                and normal_start(record.get("actual_start")) == DEMO_START)


def scan_data(data):
    keep, quarantine = [], []
    groups, latest_groups, demo_ids = {}, {}, set()
    invalid_lines = 0
    for line in data.splitlines(keepends=True):
        try:
            record = json.loads(line)
        except (ValueError, UnicodeDecodeError):
            invalid_lines += bool(line.strip())
            keep.append(line)
            continue
        if demo_record(record):
            quarantine.append(line)
            if isinstance(record.get("video_id"), str):
                demo_ids.add(record["video_id"])
            continue
        keep.append(line)
        if not isinstance(record, dict):
            continue
        vid = record.get("video_id")
        at = instant(record.get("ts"))
        viewers = record.get("viewers")
        if not isinstance(vid, str) or not at or type(viewers) is not int or viewers < 0:
            continue
        key = (vid, normal_start(record.get("actual_start", "")))
        group = groups.setdefault(key, {"latest": record, "latest_at": at,
                                        "first_at": at, "peak": viewers,
                                        "samples": {}})
        group["first_at"] = min(group["first_at"], at)
        group["peak"] = max(group["peak"], viewers)
        # Same timestamp duplicates are one observation, consistent with publisher.
        group["samples"][record["ts"]] = viewers
        if at >= group["latest_at"]:
            group["latest"], group["latest_at"] = record, at
        old = latest_groups.get(vid)
        if old is None or at >= groups[old]["latest_at"]:
            latest_groups[vid] = key
    return {"clean": b"".join(keep), "quarantine": b"".join(quarantine),
            "removed_rows": len(quarantine), "invalid_lines_preserved": invalid_lines,
            "demo_ids": demo_ids, "groups": groups, "latest_groups": latest_groups}


def recover_state(state, scanned, now, recent_hours=2):
    # Deep copy so caller can prove dry-run did not mutate its input object.
    recovered = json.loads(json.dumps(state))
    if not isinstance(recovered, dict) or not isinstance(recovered.get("streams"), dict):
        raise ValueError("state must contain streams object")
    streams = recovered["streams"]
    changes = []
    unresolved = []
    for vid in sorted(set(streams) | scanned["demo_ids"]):
        entry = streams.get(vid)
        if not isinstance(entry, dict):
            continue
        old = dict(entry)
        latest_key = scanned["latest_groups"].get(vid)
        group = scanned["groups"].get(latest_key)
        contaminated = (vid in scanned["demo_ids"]
                        or bool(DEMO_TITLE.fullmatch(str(entry.get("title", "")))))
        if group is None:
            if DEMO_ID.fullmatch(vid):
                del streams[vid]
                changes.append({"video_id": vid, "action": "removed_synthetic_id_no_genuine_rows"})
            elif contaminated:
                unresolved.append(vid)
            continue
        if contaminated:
            latest = group["latest"]
            for target, source in [("title", "title"), ("channel", "channel"),
                                   ("url", "url"), ("actual_start", "actual_start")]:
                if source in latest:
                    entry[target] = latest[source]
            entry["last_viewers"] = latest["viewers"]
            entry["last_seen"] = group["latest_at"].astimezone(ICT).strftime("%Y-%m-%d %H:%M:%S")
            old_first = instant(old.get("first_seen"))
            trusted_old_metadata = (not DEMO_TITLE.fullmatch(str(old.get("title", "")))
                                    and normal_start(old.get("actual_start")) != DEMO_START)
            first_at = min(old_first, group["first_at"]) if old_first and trusted_old_metadata else group["first_at"]
            entry["first_seen"] = first_at.astimezone(ICT).strftime("%Y-%m-%d %H:%M:%S")
            clean_samples = sorted(group["samples"].items(), key=lambda x: instant(x[0]))[-300:]
            entry["samples"] = [value for _, value in clean_samples]
            # The mock can only generate 100/200/300, so >300 cannot be inflated by it.
            old_peak = old.get("peak_viewers", 0)
            preserve_peak = old_peak if type(old_peak) is int and old_peak > 300 else 0
            entry["peak_viewers"] = max(preserve_peak, group["peak"])
        recent = now - timedelta(hours=recent_hours) <= group["latest_at"] <= now + timedelta(minutes=2)
        if recent:
            # Poll eligibility only; no new sample or authoritative live status added.
            entry["ended"] = False
            entry["missed"] = 0
            entry.pop("ended_confirmed", None)
            entry.pop("end_time", None)
        if old != entry:
            changes.append({"video_id": vid,
                            "action": "repair_and_revalidate" if contaminated and recent else
                                      "repair_from_genuine_rows" if contaminated else "revalidate_recent",
                            "changed_fields": sorted(k for k in set(old) | set(entry)
                                                     if old.get(k) != entry.get(k)),
                            "latest_genuine_at": group["latest_at"].isoformat()})
    return recovered, changes, unresolved


def write_private_new(path, content):
    with open(path, "xb") as file:
        os.chmod(path, 0o600)
        file.write(content)
        file.flush()
        os.fsync(file.fileno())


def rewrite_same_inode(path, data, expected_inode):
    with open(path, "r+b") as file:
        if os.fstat(file.fileno()).st_ino != expected_inode:
            raise RuntimeError("inode changed before rewrite")
        file.write(data)
        file.truncate()
        file.flush()
        os.fsync(file.fileno())
    if path.stat().st_ino != expected_inode:
        raise RuntimeError("inode changed during rewrite")


def execute(args):
    jsonl, state_path = Path(args.jsonl), Path(args.state)
    expected = json.loads(Path(args.expected_plan).read_text()) if args.expected_plan else None
    if args.apply and expected is None:
        raise ValueError("--apply requires --expected-plan from stopped-writer dry-run")
    recent_hours = expected["recent_hours"] if expected else getattr(args, "recent_hours", 2)
    if not isinstance(recent_hours, (int, float)) or not 0 < recent_hours <= 24:
        raise ValueError("--recent-hours must be greater than 0 and at most 24")
    now_text = expected["as_of"] if expected else args.now
    now = instant(now_text) if now_text else datetime.now(ICT)
    if not now:
        raise ValueError("invalid --now")
    with open(str(jsonl) + ".lock", "a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        raw_bytes, state_bytes = jsonl.read_bytes(), state_path.read_bytes()
        before = {"jsonl_sha256": sha(raw_bytes), "jsonl_inode": jsonl.stat().st_ino,
                  "state_sha256": sha(state_bytes), "state_inode": state_path.stat().st_ino}
        if args.apply and (expected["before"] != before
                           or expected["jsonl"] != str(jsonl.resolve())
                           or expected["state"] != str(state_path.resolve())):
            raise RuntimeError("expected hashes/inodes/paths changed; refusing apply")
        scanned = scan_data(raw_bytes)
        state = json.loads(state_bytes)
        recovered, changes, unresolved = recover_state(state, scanned, now, recent_hours=recent_hours)
        new_state = (json.dumps(recovered, ensure_ascii=False, indent=2) + "\n").encode()
        plan = {"version": 1, "as_of": now.isoformat(), "recent_hours": recent_hours,
                "jsonl": str(jsonl.resolve()), "state": str(state_path.resolve()),
                "before": before,
                "after": {"jsonl_sha256": sha(scanned["clean"]), "state_sha256": sha(new_state)},
                "removed_rows": scanned["removed_rows"],
                "removed_video_ids": sorted(scanned["demo_ids"]),
                "quarantine_sha256": sha(scanned["quarantine"]),
                "invalid_lines_preserved": scanned["invalid_lines_preserved"],
                "state_changes": changes, "unresolved_contaminated_state_ids": unresolved}
        if args.apply:
            if expected != plan:
                raise RuntimeError("repair plan changed; refusing apply")
            if unresolved:
                raise RuntimeError("contaminated real-ID states lack genuine rows; inspect before apply")
            backup = Path(args.backup_dir)
            backup.mkdir(mode=0o700, parents=True, exist_ok=False)
            write_private_new(backup / "live_data.before.jsonl", raw_bytes)
            write_private_new(backup / "state.before.json", state_bytes)
            write_private_new(backup / "demo-quarantine.jsonl", scanned["quarantine"])
            write_private_new(backup / "plan.json", (json.dumps(plan, ensure_ascii=False, indent=2) + "\n").encode())
            # Recheck immediately before mutation: state has no shared lock.
            if sha(state_path.read_bytes()) != before["state_sha256"]:
                raise RuntimeError("state writer active; backup saved but no rewrite performed")
            rewrite_same_inode(jsonl, scanned["clean"], before["jsonl_inode"])
            rewrite_same_inode(state_path, new_state, before["state_inode"])
            verified = {"jsonl_sha256": sha(jsonl.read_bytes()), "state_sha256": sha(state_path.read_bytes())}
            if verified != plan["after"]:
                raise RuntimeError("post-write hashes differ from approved plan")
            receipt = {"applied": True, "completed_at": datetime.now(ICT).isoformat(),
                       "removed_rows": scanned["removed_rows"], "state_changes": len(changes),
                       "verified": verified, "inodes_preserved": True}
            write_private_new(backup / "receipt.json", (json.dumps(receipt, indent=2) + "\n").encode())
            print(json.dumps(receipt, sort_keys=True))
        else:
            if args.plan_out:
                write_private_new(Path(args.plan_out), (json.dumps(plan, ensure_ascii=False, indent=2) + "\n").encode())
            print(json.dumps({"applied": False, "as_of": plan["as_of"], "before": before,
                              "after": plan["after"], "removed_rows": plan["removed_rows"],
                              "removed_videos": len(plan["removed_video_ids"]),
                              "state_changes": len(changes),
                              "invalid_lines_preserved": plan["invalid_lines_preserved"],
                              "unresolved_contaminated_state_ids": unresolved}, sort_keys=True))
        return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jsonl", required=True)
    parser.add_argument("--state", required=True)
    parser.add_argument("--backup-dir", required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", dest="apply", action="store_false")
    mode.add_argument("--apply", dest="apply", action="store_true")
    parser.set_defaults(apply=False)
    parser.add_argument("--expected-plan")
    parser.add_argument("--plan-out")
    parser.add_argument("--now", help="ISO timestamp; apply reuses the dry-run plan timestamp")
    parser.add_argument("--recent-hours", type=float, default=2,
                        help="genuine-observation window for poll revalidation, at most 24 (default: 2)")
    args = parser.parse_args()
    if args.apply and args.plan_out:
        parser.error("--plan-out is only available for dry-run")
    try:
        execute(args)
    except (ValueError, RuntimeError) as error:
        parser.exit(2, f"Refused: {error}\n")


if __name__ == "__main__":
    main()
