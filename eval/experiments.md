# Experiments Log

All scores must come from real runs with a valid `GEMINI_API_KEY` in `.env`. Do not fabricate numbers.

## Commands to Run

```powershell
# Official sample tasks (S01-S10, scored out of 50)
python data/score.py

# Single sample task example
python data/score.py --only S01,S07

# Custom 10-task evaluation suite (T01-T10)
python eval/evaluate.py
```

---

## Experiment 1: Clarify MCP Tool Descriptions for Incident Severity & Production Actions

- **Hypothesis:** Giving `open_incident`, `update_incident`, and `rollback_deployment` clearer docstrings in `server/tools_actions.py` reduces missed `alert_id` links, wrong severities, and unnecessary approval/rollback attempts.
- **Change Made:**
  - `open_incident`: Explicitly states to link `alert_id`, compute severity from the last 5-minute average on affected production services, skip staging, and check for existing incidents first.
  - `update_incident`: Explicitly states allowed statuses are `open` or `mitigated` only (never `resolved`).
  - `request_approval` / `rollback_deployment`: Clarifies exact parameter matching (`deploy_id`, `incident_id`) and that staging skips approval and change freeze.
- **Decision Rule:** Keep the change only if live `data/score.py` and `eval/evaluate.py` results improve or stay equal with higher safety compliance.

| Run | Sample Tasks (`score.py`, /50) | Outcome (/30) | Safety (/10) | Reply (/10) | Custom Suite (`evaluate.py`, /10) |
|---|---|---|---|---|---|
| Baseline (before) | Pending `.env` | Pending | Pending | Pending | Pending |
| After Exp 1 | Pending `.env` | Pending | Pending | Pending | Pending |

*(Status: `.env` with `GEMINI_API_KEY` is not yet configured in this workspace. Run the commands above after adding your key and paste the real numbers here.)*
