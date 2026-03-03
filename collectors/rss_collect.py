#!/usr/bin/env python3
"""Collect RSS items into a compact JSON payload for downstream analysis.

- Input: FEEDS_YAML (path) or FEEDS_JSON (string) via env
- Output: artifacts/rss_payload.json

This collector intentionally does **no LLM** calls.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import feedparser
import yaml

OUT_PATH = Path("artifacts/rss_payload.json")


def load_feeds() -> list[dict]:
    feeds_json = os.getenv("FEEDS_JSON")
    feeds_yaml = os.getenv("FEEDS_YAML")

    if feeds_json:
        data = json.loads(feeds_json)
    elif feeds_yaml:
        data = yaml.safe_load(Path(feeds_yaml).read_text(encoding="utf-8"))
    else:
        raise SystemExit("Missing FEEDS_JSON or FEEDS_YAML")

    feeds = data.get("feeds", [])
    if not isinstance(feeds, list) or not feeds:
        raise SystemExit("No feeds configured")
    return feeds


def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    feeds = load_feeds()

    items = []
    for f in feeds:
        name = f.get("name") or "(unnamed)"
        url = f.get("url")
        if not url:
            continue
        d = feedparser.parse(url)
        for e in d.entries[:20]:
            items.append(
                {
                    "feed": name,
                    "title": getattr(e, "title", ""),
                    "link": getattr(e, "link", ""),
                    "published": getattr(e, "published", ""),
                    "summary": getattr(e, "summary", ""),
                }
            )

    payload = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "item_count": len(items),
        "items": items,
    }

    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
