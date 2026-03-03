#!/usr/bin/env python3
"""Run Ledger: lightweight observability for OpenClaw cron / automation runs.

Design goals:
- Append-only JSONL
- Minimal, result-focused fields (no chain-of-thought)
- Built-in redaction for obvious secrets

Typical usage (inside any script):

    from scripts.run_ledger import ledger_event

    with ledger_event(job_name="Daily IT Brief") as ev:
        ev.note("start")
        ... do work ...
        ev.set_outputs(telegram_sent=True, telegram_msg_chars=len(msg))

Environment:
- RUN_LEDGER_DIR: where to write JSONL files (default: ./run_ledger)
"""

from __future__ import annotations

import json
import os
import re
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, Optional


_SECRET_PATTERNS = [
    # common key/token shapes
    re.compile(r"(?i)(api[_-]?key|token|secret|password)\s*[:=]\s*['\"]?([A-Za-z0-9_\-]{12,})"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9_\-\.]{12,}"),
]


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def redact_text(s: str) -> str:
    out = s
    for pat in _SECRET_PATTERNS:
        out = pat.sub(lambda m: m.group(0).split(m.group(2))[0] + "***REDACTED***", out)
    return out


def safe(obj: Any) -> Any:
    """Recursively redact strings in a JSON-serializable structure."""
    if isinstance(obj, str):
        return redact_text(obj)
    if isinstance(obj, list):
        return [safe(x) for x in obj]
    if isinstance(obj, dict):
        return {k: safe(v) for k, v in obj.items()}
    return obj


def ledger_dir() -> Path:
    return Path(os.getenv("RUN_LEDGER_DIR", "run_ledger")).resolve()


def ledger_path_for_today() -> Path:
    d = ledger_dir()
    d.mkdir(parents=True, exist_ok=True)
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return d / f"{day}.jsonl"


@dataclass
class LedgerEvent:
    job_name: str
    run_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    trigger: str = "manual"
    started_at: str = field(default_factory=utc_now)
    ended_at: Optional[str] = None
    duration_ms: Optional[int] = None
    status: str = "running"  # running|success|fail|partial
    notes: list[str] = field(default_factory=list)
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: Dict[str, Any] = field(default_factory=dict)
    errors: list[Dict[str, Any]] = field(default_factory=list)
    tool_calls: Dict[str, int] = field(default_factory=dict)
    privacy: Dict[str, Any] = field(default_factory=lambda: {"redactions_applied": True})

    def note(self, msg: str) -> None:
        self.notes.append(redact_text(msg)[:500])

    def add_error(self, type_: str, where: str, message: str, count: int = 1) -> None:
        self.errors.append({"type": type_, "where": where, "message": redact_text(message)[:800], "count": count})

    def add_tool_call(self, tool: str, n: int = 1) -> None:
        self.tool_calls[tool] = int(self.tool_calls.get(tool, 0)) + int(n)

    def set_inputs(self, **kw: Any) -> None:
        self.inputs.update(kw)

    def set_outputs(self, **kw: Any) -> None:
        self.outputs.update(kw)

    def finalize(self, status: str) -> None:
        self.status = status


def append_event(ev: LedgerEvent) -> Path:
    path = ledger_path_for_today()
    record = safe(ev.__dict__)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return path


@contextmanager
def ledger_event(job_name: str, trigger: str = "cron") -> Iterator[LedgerEvent]:
    start = time.time()
    ev = LedgerEvent(job_name=job_name, trigger=trigger)
    try:
        yield ev
        ev.finalize("success")
    except Exception as e:
        ev.add_error("exception", "runtime", str(e))
        ev.finalize("fail")
        raise
    finally:
        ev.ended_at = utc_now()
        ev.duration_ms = int((time.time() - start) * 1000)
        append_event(ev)


if __name__ == "__main__":
    # quick self-test
    with ledger_event("run_ledger self-test", trigger="manual") as ev:
        ev.note("hello")
        ev.set_inputs(example=1)
        ev.set_outputs(ok=True)
    print(f"Wrote ledger event to {ledger_path_for_today()}")
