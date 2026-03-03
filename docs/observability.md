# Observability (Run Ledger)

This template includes a simple, privacy-aware **Run Ledger** so you can answer:
- what ran?
- did it succeed?
- did it send Telegram?
- where did it fail?

## Files
- `scripts/run_ledger.py`: JSONL logger (append-only)
- `scripts/status_report.py`: short status output for humans / Telegram

## Recommended usage
In any server-side script (OpenClaw cron), wrap your run:

```python
from scripts.run_ledger import ledger_event

with ledger_event(job_name="Daily IT Brief") as ev:
    ev.set_inputs(source="rss", items=23)
    # ... do work ...
    ev.set_outputs(telegram_sent=True, telegram_msg_chars=len(msg))
```

## Privacy
- Ledger redacts obvious `token/api_key/secret/password` patterns.
- Do not log full payloads or full user text.

## Telegram integration (optional)
You can post status summaries by calling:

```bash
python3 scripts/status_report.py --last 10
python3 scripts/status_report.py --failures --last 20
```

Then send that text via your OpenClaw messaging step.
