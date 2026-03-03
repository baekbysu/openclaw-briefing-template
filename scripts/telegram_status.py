#!/usr/bin/env python3
"""Telegram status-card helper (format + tiny state).

This is a small helper you can use from your OpenClaw agent / server-side scripts
to maintain a single Telegram "status card" message that gets edited as work progresses.

Goals
- Standardized status card format: [진행중]/[완료]/[실패]
- Privacy-safe by default (best-effort redaction)
- No OpenClaw/Telegram tool calls inside this module (format-only)

Typical pattern
1) Create a status card message (reply-to the user's request)
2) Edit the same message as phases change
3) Final edit marks it as [완료] or [실패]

NOTE
- `[[reply_to_current]]` is an OpenClaw reply-threading tag. It must be the first token.
- If you send messages via the OpenClaw `message` tool directly, use `replyTo` when available.
"""

from __future__ import annotations

import json
import os
import re
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


# Optional tiny state file (non-sensitive). Disable by not calling save_last/load_last.
STATE_DIR = Path(os.getenv("STATUS_STATE_DIR", "./request_status")).resolve()
STATE_PATH = STATE_DIR / "last.json"

# Very conservative redaction (defense-in-depth).
_SECRET_RE = re.compile(r"(?i)(api[_-]?key|token|secret|password)\s*[:=]\s*[^\s]{6,}")
_BEARER_RE = re.compile(r"(?i)bearer\s+[^\s]{12,}")


def utc_ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def redact(s: str) -> str:
    s = _SECRET_RE.sub(r"\1: ***REDACTED***", s)
    s = _BEARER_RE.sub("Bearer ***REDACTED***", s)
    return s


def new_request_id(prefix: str = "R") -> str:
    dt = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    short = uuid.uuid4().hex[:6]
    return f"{prefix}-{dt}-{short}"


@dataclass
class Card:
    request_id: str
    title: str
    state: str  # running|done|failed
    step_i: int
    step_n: int
    phase: str
    detail: str
    started_at_monotonic: float

    def render(self, *, reply_to_current: bool = False) -> str:
        if self.state == "done":
            head = "[완료]"
        elif self.state == "failed":
            head = "[실패]"
        else:
            head = "[진행중]"

        elapsed = int(time.monotonic() - self.started_at_monotonic)
        title = redact(self.title).strip()
        phase = redact(self.phase).strip()
        detail = redact(self.detail).strip()

        body = "\n".join(
            [
                f"{head} #{self.request_id} {title}",
                f"- 단계: {self.step_i}/{self.step_n} — {phase}",
                f"- 작업: {detail}",
                f"- 업데이트: {utc_ts()} (경과 {elapsed}s)",
            ]
        )

        if reply_to_current:
            return "[[reply_to_current]] " + body
        return body


def make_card(
    request_id: str,
    title: str,
    state: str,
    step_i: int,
    step_n: int,
    phase: str,
    detail: str,
    *,
    started_at_monotonic: Optional[float] = None,
) -> Card:
    return Card(
        request_id=request_id,
        title=title,
        state=state,
        step_i=step_i,
        step_n=step_n,
        phase=phase,
        detail=detail,
        started_at_monotonic=started_at_monotonic if started_at_monotonic is not None else time.monotonic(),
    )


def save_last(mapping: Dict[str, Any]) -> None:
    """Persist the last status message mapping (non-sensitive)."""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")


def load_last() -> Optional[Dict[str, Any]]:
    if not STATE_PATH.exists():
        return None
    try:
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return None
