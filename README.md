# openclaw-briefing-template

A practical template for **daily briefings** powered by:

- **GitHub Actions** (data collection only → uploads an **artifact**)
- **OpenClaw cron** on your server (analysis + formatting + Telegram delivery)

This pattern avoids common failure modes:
- LLM quota/model issues inside CI
- leaking secrets in CI logs
- duplicated schedules (Actions + server cron)

## What’s included

### Diagram (how it works)

![Pipeline diagram](docs/images/pipeline.svg)

### Screenshot-style reference (Artifacts)

![Actions artifacts mock](docs/images/actions_artifacts_mock.svg)

### Observability (Run Ledger)
This repo includes a tiny, privacy-aware **Run Ledger** so you can see what ran, what failed, and what was sent.

See: `docs/observability.md`

### Telegram status card helper (optional)
If you want a single Telegram message that updates in-place (edit) as a task runs, see:
- `scripts/telegram_status.py`

![Telegram status card mock](docs/images/status_card_mock.svg)

#### Tip: enable Telegram reply threading (recommended)
In your OpenClaw config (`~/.openclaw/openclaw.json`), you can enable reply threading so replies stay attached:

```jsonc
{
  "channels": {
    "telegram": {
      "replyToMode": "all"
    }
  }
}
```

Then restart the gateway:

```bash
openclaw gateway restart
```

### 1) RSS briefing collector (Actions)
- Collects RSS items (no LLM)
- Writes `artifacts/rss_payload.json`
- Uploads as an Actions artifact `rss-payload`

### 2) Garmin activity payload collector (Actions)
- Collects recent Garmin activity data (no LLM)
- Writes `artifacts/garmin_payload.json`
- Uploads as an Actions artifact `garmin-payload`

### 3) OpenClaw-side scripts (server)
Example scripts are provided in `docs/` to:
- download latest successful run artifacts
- generate a one-message Telegram briefing/coaching message

> This repo contains **no secrets**. Use GitHub Actions Secrets for Garmin creds if you enable Garmin.

---

## Quick start (RSS only)

1) Fork this repo.

2) Edit `sample_config/feeds.example.yaml` → copy to `feeds.yaml` in your own private repo, or store it as an Actions secret (recommended).

3) Enable the workflow:
- `.github/workflows/collect_rss.yml`

4) Run it once manually (Actions → Run workflow) and confirm an artifact named `rss-payload` exists.

5) On your OpenClaw server, set up a cron job that downloads the artifact and sends Telegram.

See: `docs/openclaw_cron_example.md`

---

## Security notes (read this)
- Do **not** store API keys in this repo.
- Prefer: GitHub Actions Secrets + server-side secrets.
- Be careful with paywalled sources; RSS is usually safe but article extraction can fail.

See: `SECURITY.md`

---

## License
MIT
