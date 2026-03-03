#!/usr/bin/env python3
"""Collect a recent Garmin activity payload into JSON for downstream analysis.

- Input (env): GARMIN_EMAIL, GARMIN_PASSWORD
- Output: artifacts/garmin_payload.json

No LLM calls. Designed for GitHub Actions.
"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path

from garminconnect import Garmin

OUT_PATH = Path("artifacts/garmin_payload.json")


def get_env(key: str):
    v = os.getenv(key)
    return v.strip() if v else None


GARMIN_EMAIL = get_env("GARMIN_EMAIL")
GARMIN_PASSWORD = get_env("GARMIN_PASSWORD")


def get_recent_garmin_data():
    client = Garmin(GARMIN_EMAIL, GARMIN_PASSWORD)
    client.login()

    activities = client.get_activities(0, 5)
    now = datetime.now()

    for act in activities:
        st = act.get("startTimeLocal")
        if not st:
            continue
        start_time = datetime.strptime(st, "%Y-%m-%d %H:%M:%S")
        if now - start_time < timedelta(hours=24):
            aid = act["activityId"]
            return act, client.get_activity_splits(aid), client.get_activity_details(aid)
    return None


def process_data(summary, splits, details):
    laps = []
    for lap in splits.get("lapDTOs", []):
        speed = lap.get("averageSpeed", 0) or 0
        pace = round(1000 / (speed * 60), 2) if speed > 0 else 0
        avg_hr = (
            lap.get("averageHeartRate")
            or lap.get("avgHeartRate")
            or lap.get("avgHR")
            or lap.get("averageHR")
            or 0
        )
        laps.append({
            "lap": (lap.get("lapIndex", 0) or 0) + 1,
            "avg_hr": avg_hr,
            "pace_min_per_km": pace,
        })

    metrics_list = details.get("activityDetailMetrics", [])
    descriptors = [d.get("key") for d in details.get("metricDescriptors", [])]
    idx_hr = descriptors.index("directHeartRate") if "directHeartRate" in descriptors else -1
    idx_speed = descriptors.index("directSpeed") if "directSpeed" in descriptors else -1
    idx_duration = descriptors.index("sumDuration") if "sumDuration" in descriptors else -1

    trends = []
    last_sampled_minute = -1
    for entry in metrics_list:
        m = entry.get("metrics", [])
        if len(m) <= max(idx_hr, idx_speed, idx_duration):
            continue
        cur_sec = m[idx_duration]
        cur_min = int(cur_sec // 60)
        if cur_min > last_sampled_minute:
            speed = m[idx_speed] if idx_speed != -1 and m[idx_speed] else 0
            trends.append({
                "minute": cur_min,
                "hr": m[idx_hr] if idx_hr != -1 else 0,
                "pace_min_per_km": round(1000 / (speed * 60), 2) if speed > 0 else 0,
            })
            last_sampled_minute = cur_min

    avg_hr_summary = (
        summary.get("averageHR")
        or summary.get("averageHeartRate")
        or summary.get("avgHR")
        or 0
    )
    hr_samples = [t.get("hr") for t in trends if t.get("hr")]
    avg_hr_trend = round(sum(hr_samples) / len(hr_samples), 1) if hr_samples else 0

    payload = {
        "generated_at": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "activity": {
            "name": summary.get("activityName"),
            "distance_km": round((summary.get("distance", 0) or 0) / 1000, 2),
            "duration_min": round((summary.get("duration", 0) or 0) / 60, 1),
            "start_time_local": summary.get("startTimeLocal"),
            "activity_id": summary.get("activityId"),
            "avg_hr": avg_hr_summary or avg_hr_trend,
            "avg_hr_source": "summary" if avg_hr_summary else ("trend" if avg_hr_trend else "none"),
        },
        "laps": laps,
        "trends": trends,
    }
    return payload


def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    if not GARMIN_EMAIL or not GARMIN_PASSWORD:
        print("Missing GARMIN_EMAIL/GARMIN_PASSWORD")
        raise SystemExit(2)

    res = get_recent_garmin_data()
    if not res:
        print("No recent activity (<24h).")
        return

    summary, splits, details = res
    payload = process_data(summary, splits, details)

    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
