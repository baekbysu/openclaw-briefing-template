# OpenClaw cron example (server-side)

This repo only collects payloads and uploads them as GitHub Actions artifacts.

On your always-on OpenClaw server, create cron jobs that:
1) download the latest successful artifact
2) analyze it with your LLM
3) send the final message to Telegram

## Example: download RSS artifact

```bash
python3 scripts/fetch_artifact.py --repo <owner>/<repo> --workflow "Collect RSS payload (artifact)" \
  --artifact rss-payload --out /tmp/rss_payload.json
```

Then generate a Telegram message from the JSON.

## Example: download Garmin artifact

```bash
python3 scripts/fetch_artifact.py --repo <owner>/<repo> --workflow "Collect Garmin payload (artifact)" \
  --artifact garmin-payload --out /tmp/garmin_payload.json
```

## Notes
- Prefer gh CLI auth on the server (`gh auth login`).
- Keep Telegram/LLM keys on the server, not in GitHub.
- Consider making the repo private if artifacts contain sensitive data.
