# Security

This template is designed to be shareable. Keep it that way.

## Do not commit secrets
- No API keys, tokens, cookies, or credentials.
- Do not commit `.env`, `feeds.yaml`, or any credential JSON.

## Recommended secret handling
- **GitHub Actions Secrets** for:
  - `GARMIN_EMAIL`, `GARMIN_PASSWORD` (only if you enable Garmin)
- **Server-side secrets** (OpenClaw host) for Telegram / LLM keys.

## Artifact safety
Artifacts may contain:
- RSS titles/links/snippets
- Garmin activity summaries

Treat artifacts as potentially sensitive.

## Logs
Ensure your scripts do not print secrets or full payloads.

## Threat model
- CI logs and artifacts are accessible to anyone with access to your repo.
- If you need stronger privacy, keep the repo private or encrypt artifacts.
