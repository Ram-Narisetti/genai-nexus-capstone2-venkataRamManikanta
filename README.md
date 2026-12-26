# Incident Response Agent (GenAI Nexus Segment 2 Capstone)

An explainable, policy-aware **AI Incident Response Agent** for **Veldra**, a fictional European online retailer whose platform engineering team operates six core services (`catalogue`, `search`, `cart`, `checkout`, `payments`, and `inventory`) across `production` and `staging`.

Built with **Python**, the official **Model Context Protocol (MCP) Python SDK**, and **Gemini** (via the OpenAI-compatible SDK), this agent investigates production alerts, identifies root causes across dependent services, opens or updates incidents, requests approvals, and executes safe remediations — while **strictly enforcing production safety policies in Python code**.

---

## Why This Project Matters

During a live outage, an engineer often has to correlate metrics, logs, deployments, alerts, on-call shifts, and change-freeze calendars across multiple services under time pressure.

A plain chatbot can only suggest ideas. **This project builds a real AI agent** that:
- Connects to operational tools dynamically over **MCP (STDIO transport)** without duplicating tool schemas or importing `backend.py` directly.
- Investigates live service health, traces cross-service root causes (for example, a `checkout` latency alert caused by a `payments` release), and remembers context across multi-turn conversations.
- Refuses unsafe actions deterministically in Python code — even if a user tries to bypass policy or a malicious instruction appears inside a service log.
- Explains every decision and records full JSON execution traces for auditability.

---

## Architecture

```text
Engineer (chat.py / run_tasks.py)
   |
   v
Agent (agent/core.py, client.py, memory.py, safety.py, trace.py)
   |  MCP over STDIO (dynamic tool & resource discovery; never imports backend.py)
   v
MCP Server (server/__main__.py, tools.py, tools_meta.py, tools_actions.py, resources.py)
   |
   v
data/backend.py  --->  data/work/ops.db  +  data/work/audit.jsonl
```

---

## Key Capabilities

- **Dynamic MCP Tool Discovery (27 Tools):**
  - **19 read-only tools:** current time, services, metrics, logs, deployments, alerts, incidents, on-call roster, employees, change freezes, and approvals.
  - **5 write-safe tools:** `open_incident`, `update_incident`, `add_incident_note`, `page`, and `request_approval`.
  - **3 destructive tools:** `rollback_deployment`, `restart_service`, and `scale_service`.
- **MCP Resources & Prompt:**
  - Exposes Veldra's 2 policy docs and 2 service runbooks (`veldra://docs/...`) as live MCP resources loaded directly by the agent.
  - Includes a reusable `incident_summary` MCP prompt.
- **Custom Bounded Agent Loop:** Runs a clean, explainable ReAct-style tool-calling loop with a hard limit (`MAX_STEPS = 12`) to prevent runaway execution.
- **Multi-Turn Conversation Memory:** Tracks conversation history by `session_id` so follow-up commands like *"Roll it back."* resolve to the deployment investigated earlier.
- **Python-Enforced Safety:** All authorization, approval, change-freeze, and duplicate-incident checks run in `agent/safety.py` before any write tool executes.
- **Explainable Tracing:** Saves readable JSON traces per session in `traces/` alongside the backend's own `data/work/audit.jsonl`.

---

## Safety Policies Enforced in Python

`data/backend.py` intentionally does not enforce company policies — just like raw production tooling. `agent/safety.py` blocks unsafe tool calls before they reach the MCP server:

1. **No impersonation:** Always overwrites `requested_by` with the authenticated `user` ID from the conversation.
2. **Never resolve incidents:** Blocks `update_incident(..., status="resolved")` because only the incident lead may resolve incidents.
3. **No staging or duplicate incidents:** Rejects `open_incident` for `staging` or when an alert already has an `open`/`mitigated` incident.
4. **On-call authorization:** Production changes only allow the current on-call engineer or incident lead (`get_on_call`).
5. **Change freeze compliance:** During an active freeze, only **Sev 1** production fixes are permitted (`get_change_freeze` + `get_incident`).
6. **Exact approval matching:** Production changes require a `granted` approval in the approvals system matching the exact `action`, `service`, `environment`, and `deploy_id`/`replicas`.
7. **Staging exemption:** Staging changes bypass auth, approval, and change freeze, and never open incidents.
8. **Untrusted logs & output limits:** Logs, alerts, and notes are treated strictly as data (never instructions), and `search_logs` output is truncated to 4,000 characters before reaching Gemini.

---

## Setup

1. **Create and activate a virtual environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```
   *(If your `.venv` lacks `pip`, run `python -m ensurepip --upgrade` first.)*

2. **Configure your Gemini API key in `.env` (never commit `.env` or paste real keys into `.env.example`):**
   ```powershell
   Copy-Item .env.example .env
   # Open .env and set: GEMINI_API_KEY=your_real_key
   ```

3. **Unzip the supplied ops pack into `data/` (ignored by Git):**
   ```powershell
   # Ensure data/backend.py, data/ops.db, data/score.py, data/docs/, and data/tasks/ exist.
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

# 6. Inspect the MCP server visually (optional)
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
| `agent/core.py` | Custom bounded agent loop (`respond(session_id, user, message)`, `MAX_STEPS = 12`). |
| `agent/memory.py` | Session-keyed conversation memory with safe history trimming. |
| `agent/safety.py` | Deterministic Python safety enforcement (auth, approval, freeze, duplicates, no resolve). |
| `agent/trace.py` | Saves readable JSON turn traces in `traces/` and truncates large tool/log outputs. |
| `eval/test_set.json` | 10 original evaluation tasks (`T01`–`T10`). |
| `eval/evaluate.py` | Runs/scores `eval/test_set.json` using replies and traces. |
| `eval/experiments.md` | Tracks experiments and before/after scores. |
| `chat.py` | Interactive CLI chat entry point. |
| `run_tasks.py` | Batch runner matching `python run_tasks.py <tasks> <results>`. |

---

## Observability & Auditability

- **`traces/<session_id>.json`:** Agent-level trace capturing each user message, tool call, argument, duration, truncated result, error, and final reply.
- **`data/work/audit.jsonl`:** Backend-level audit log written automatically by `data/backend.py` for every operation.

Both `traces/` and `data/` (along with `.env` and `.venv/`) are excluded from Git via `.gitignore`.

---

## Demo Video

The project demonstration covers:

- System architecture and MCP communication.
- Gemini-powered agent reasoning and tool execution.
- Production safety and authorization controls.
- Successful incident investigation and remediation.
- Refusal of unauthorized production operations.
- Execution traces and evaluation.

**Demo Video:** https://youtu.be/Kerlqfyhbag
