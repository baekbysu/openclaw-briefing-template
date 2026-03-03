#!/usr/bin/env python3
"""Generate a human-readable status report from Run Ledger JSONL files.

Examples:
  python3 scripts/status_report.py --last 10
  python3 scripts/status_report.py --failures

This is designed to be pasted into Telegram (short, factual, no secrets).
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


def ledger_dir() -> Path:
    return Path(os.getenv("RUN_LEDGER_DIR", "run_ledger")).resolve()


def read_events(limit: int = 50) -> List[Dict[str, Any]]:
    d = ledger_dir()
    if not d.exists():
        return []
    # read most recent files
    files = sorted(d.glob("*.jsonl"), reverse=True)
    events: List[Dict[str, Any]] = []
    for fp in files:
        with open(fp, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    events.append(json.loads(line))
                except Exception:
                    continue
        if len(events) >= limit:
            break
    return events[:limit]


def fmt(ev: Dict[str, Any]) -> str:
    name = ev.get("job_name", "(unknown)")
    status = ev.get("status", "?")
    dur = ev.get("duration_ms")
    dur_s = f"{int(dur/1000)}s" if isinstance(dur, int) else "?"
    ended = ev.get("ended_at") or ev.get("started_at")
    outs = ev.get("outputs", {}) or {}
    sent = outs.get("telegram_sent")
    sent_s = "sent" if sent else ("no-send" if sent is False else "")
    return f"- {name}: {status} ({dur_s}) {sent_s} @ {ended}".strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--last", type=int, default=10)
    ap.add_argument("--failures", action="store_true")
    args = ap.parse_args()

    events = read_events(limit=max(args.last, 50))
    if args.failures:
        events = [e for e in events if e.get("status") in ("fail", "partial")]

    events = events[: args.last]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    if not events:
        print(f"[OpenClaw Status] {now}\n- No ledger events found")
        return

    print(f"[OpenClaw Status] {now}")
    for ev in events:
        print(fmt(ev))


if __name__ == "__main__":
    main()
