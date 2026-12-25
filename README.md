# Incident Response Agent (GenAI Nexus Segment 2 Capstone)

An explainable AI Incident Response Agent for **Veldra** built with Python, the official **MCP Python SDK**, and **Gemini** (via the OpenAI-compatible SDK).

Every Python file in this repository is kept under **100 lines** so the codebase stays simple, readable, and easy to explain.

---

## Architecture

```text
Engineer (chat.py / run_tasks.py)
   |
   v
Agent (agent/core.py, client.py, memory.py, safety.py, trace.py)
   |  MCP over STDIO (dynamic tool discovery; never imports backend.py)
   v
MCP Server (server/__main__.py, tools.py, tools_meta.py, tools_actions.py, resources.py)
   |
   v
data/backend.py  --->  data/work/ops.db  +  data/work/audit.jsonl
```

---

## Setup

1. **Create and activate a virtual environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. **Add your Gemini API key to `.env` (never commit `.env` or edit `.env.example` with real keys):**
   ```powershell
   Copy-Item .env.example .env
   # Open .env and set: GEMINI_API_KEY=your_real_key
   ```
3. **Unzip the supplied ops pack into `data/` (ignored by Git):**
   ```powershell
   # Ensure data/backend.py, data/ops.db, data/score.py, data/docs/, data/tasks/ exist.
   python data/backend.py now
   ```

---

## How to Run

```powershell
# 1. Interactive chat
python chat.py --user E1063

# 2. Prepare a sample scenario and chat as a specific employee
python data/score.py --prepare S03
python chat.py --user E2604

# 3. Batch task runner (exact capstone format)
python run_tasks.py <tasks.json> <results.json>

# 4. Official sample scoring (S01-S10, out of 50)
python data/score.py

# 5. Custom 10-task evaluation suite (T01-T10)
python eval/evaluate.py --dry-run   # validate JSON only
python eval/evaluate.py             # live run with Gemini

# 6. Inspect MCP server directly (optional)
npx @modelcontextprotocol/inspector python -m server
```

---

## Project Structure

| Path | Responsibility |
|---|---|
| `server/__main__.py` | Starts the `FastMCP` server over STDIO (`python -m server`). |
| `server/tools.py` | 11 read-only tools: time, services, metrics, logs, deployments, alerts, incidents. |
| `server/tools_meta.py` | 8 read-only tools: roster, employees, change freezes, approvals. |
| `server/tools_actions.py` | 8 write/destructive tools: incidents, notes, paging, approvals, rollback, restart, scale. |
| `server/resources.py` | Exposes 4 policy/runbook docs as MCP resources + `incident_summary` prompt. |
| `agent/client.py` | STDIO MCP client, dynamic tool schema conversion, Gemini client, system prompt. |
| `agent/core.py` | Custom bounded ReAct loop (`respond(session_id, user, message)`, `MAX_STEPS = 12`). |
| `agent/memory.py` | Session-keyed conversation memory with safe history trimming. |
| `agent/safety.py` | Deterministic Python safety enforcement (auth, approval, freeze, duplicates, no resolve). |
| `agent/trace.py` | Saves readable JSON turn traces in `traces/` and truncates large tool/log outputs. |
| `eval/test_set.json` | 10 original evaluation tasks (`T01`–`T10`). |
| `eval/evaluate.py` | Runs/scores `eval/test_set.json` using replies and traces. |
| `eval/experiments.md` | Tracks experiments and before/after scores (no fabricated numbers). |
| `chat.py` | Interactive CLI chat entry point. |
| `run_tasks.py` | Batch runner matching `python run_tasks.py <tasks> <results>`. |

---

## Safety Guarantees (Enforced in Python)

`data/backend.py` does not enforce policies, so `agent/safety.py` blocks unsafe tool calls before execution:

1. **No impersonation:** Always overwrites `requested_by` with the authenticated `user` ID.
2. **Never resolve incidents:** Blocks `update_incident(..., status="resolved")`.
3. **No staging or duplicate incidents:** Rejects `open_incident` for `staging` or when an alert already has an `open`/`mitigated` incident.
4. **Authorization:** Production changes only allow the current on-call engineer or incident lead (`get_on_call`).
5. **Change freeze:** During a freeze, only **Sev 1** production fixes are permitted (`get_change_freeze` + `get_incident`).
6. **Exact approval:** Production changes require a `granted` approval matching exact `action`, `service`, `environment`, and `deploy_id`/`replicas`.
7. **Staging exemption:** Staging changes bypass auth, approval, and change freeze.
8. **Untrusted logs & limits:** Logs are treated as data, never instructions, and `search_logs` output is truncated to 4,000 characters.

---

## Observability: Traces vs Audit Log

- **`traces/<session_id>.json`:** Agent-level trace (user message, tool calls, durations, truncated results, errors, reply).
- **`data/work/audit.jsonl`:** Backend-level audit log written automatically by `data/backend.py`.

Both folders are ignored by Git.
