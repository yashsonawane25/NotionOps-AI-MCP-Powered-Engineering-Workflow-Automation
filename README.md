# NotionOps AI — MCP-Powered Engineering Workflow Automation

> **Status:** `Prototype (Import Layout Alignment Needed)` — FastAPI GitHub webhook server and 11-tool Python MCP stdio server integrating Anthropic Claude and Notion databases (inspected commit `52ea680c90`, `2026-03-10`).

An AI-powered DevOps assistant (named **DevOps Brain MCP** in source) combining a **FastAPI GitHub webhook server** (`webhook_server.py`) and a **Python MCP stdio server** (`server.py` exposing 11 tools) with **Anthropic Claude** (`claude-sonnet-4-20250514`) and the **Notion API** to classify GitHub commits, pull requests, and issues into Notion tasks, P0/P1/P2 incidents, deployment logs, and daily standup digests.

---

## Problem Statement

Engineering teams lose context between GitHub activity (pushes, pull requests, issues) and project tracking in Notion. Manual triage of urgent hotfixes, risk review for PRs, and daily standup compilation takes recurring effort. NotionOps AI prototypes an automated pipeline that classifies GitHub events with Claude and synchronizes structured records into four Notion databases, while exposing those same capabilities to MCP-compatible clients such as Claude Desktop.

---

## Implemented Features vs. Planned / Unverified

| Component | Current Implementation in Repo | Verification Status |
| --- | --- | --- |
| **MCP Stdio Server (`server.py`)** | Defines 11 MCP tools (`analyze_commit`, `analyze_pr`, `analyze_issue`, `create_task`, `log_deployment`, `log_incident`, `update_task_status`, `get_open_tasks`, `generate_standup`, `query_project`, `process_github_push`) | Implemented in source; blocked at import time until module layout is fixed |
| **FastAPI Webhook Receiver (`webhook_server.py`)** | Routes `/webhook/github`, `/webhook/simulate`, `/events`, `/tasks`, `/standup`, `/ask`, and `/` | Implemented in source; blocked at import time until module layout is fixed |
| **Claude AI Analysis (`ai_tools.py`)** | Uses `anthropic.Anthropic` (`claude-sonnet-4-20250514`) to return structured JSON for commits, PRs, issues, standups, and project Q&A | Implemented in source |
| **Notion Async Integration (`notion_tools.py`)** | Async CRUD via `notion_client.AsyncClient` for Tasks, Deployments, Incidents, and AI Digest databases | Implemented in source |
| **Pydantic Schemas (`github_events.py`)** | Models for GitHub payloads and AI analysis outputs (`AnalyzedCommit`, `AnalyzedPR`, `AnalyzedIssue`) | Implemented in source |
| **Local Simulation Runner (`test_simulate.py`)** | Async `httpx` script posting mock push, PR, and issue events to `http://localhost:8000/webhook/simulate` | Present; runtime not independently verified |

---

## Architecture

The following diagram reflects the intended runtime flow across `webhook_server.py`, `server.py`, `ai_tools.py`, and `notion_tools.py`. Note that module imports currently require fixing the package layout (see [Known Limitations](#known-limitations)).

```mermaid
flowchart LR
  GH["GitHub Webhooks (Push / PR / Issue)"] -->|"POST /webhook/github"| API["FastAPI Webhook Server (webhook_server.py :8000)"]
  Sim["Local Test Runner (test_simulate.py)"] -->|"POST /webhook/simulate"| API
  CD["Claude Desktop / MCP Client"] -->|"MCP stdio"| MCP["MCP Server (server.py - 11 Tools)"]
  API --> AI["Claude Analysis (ai_tools.py)"]
  MCP --> AI
  API --> NT["Notion Client (notion_tools.py)"]
  MCP --> NT
  AI -->|"Messages API"| Claude["Anthropic Claude (claude-sonnet-4-20250514)"]
  NT -->|"Async CRUD"| Notion["Notion Databases (Tasks / Deployments / Incidents / Digest)"]
```

---

## MCP Tools Reference

`server.py` exposes the following 11 tools over MCP stdio:

| Tool | Description |
| --- | --- |
| `analyze_commit` | AI-classify a commit into task name, priority, category, summary, and severity |
| `analyze_pr` | AI-summarize a PR with risk level, complexity, review checklist, and suggested task |
| `analyze_issue` | AI-classify a GitHub issue into task name, priority, category, and summary |
| `create_task` | Write a task page to the Notion Tasks DB |
| `log_deployment` | Record a deployment entry in the Notion Deployments DB |
| `log_incident` | Create a P0/P1/P2 incident page in the Notion Incidents DB |
| `update_task_status` | Change task status (`To Do`, `In Progress`, `Done`, `Blocked`) by Notion page ID |
| `get_open_tasks` | Fetch up to 20 active (`To Do` / `In Progress`) tasks from Notion |
| `generate_standup` | Generate an AI standup from current Notion tasks and save it to the Digest DB |
| `query_project` | Natural language Q&A over current open tasks from Notion |
| `process_github_push` | Full pipeline: analyze commit, create Notion task, and log incident if severity is `CRITICAL` or `HIGH` |

---

## Technology Stack

- **Language:** Python 3.10+
- **MCP Framework:** `mcp>=1.0.0` (stdio server)
- **Web API:** `fastapi>=0.110.0`, `uvicorn>=0.29.0`
- **AI SDK:** `anthropic>=0.25.0`
- **Notion SDK:** `notion-client>=2.2.1`
- **Validation & Config:** `pydantic>=2.0.0`, `python-dotenv>=1.0.0`, `httpx>=0.27.0`, `apscheduler>=3.10.4`

---

## Repository Structure

> [!NOTE]
> In the inspected commit (`52ea680c90`), all Python modules live at the **repository root** rather than inside `tools/` or `schemas/` subdirectories.

```text
NotionOps-AI-MCP-Powered-Engineering-Workflow-Automation/
├── server.py                   # MCP stdio server entry point (11 tools)
├── webhook_server.py           # FastAPI GitHub webhook receiver & REST endpoints
├── ai_tools.py                 # Claude-powered analysis functions
├── notion_tools.py             # Async Notion database CRUD operations
├── github_events.py            # Pydantic models for GitHub payloads & AI outputs
├── config.py                   # Loads .env variables and Notion DB_IDS
├── test_simulate.py            # Local async httpx webhook simulation runner
├── claude_desktop_config.json  # Sample Claude Desktop MCP configuration
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template
└── README.md
```

---

## Installation & Configuration

### 1. Clone & Install Dependencies

```bash
git clone https://github.com/yashsonawane25/NotionOps-AI-MCP-Powered-Engineering-Workflow-Automation.git
cd NotionOps-AI-MCP-Powered-Engineering-Workflow-Automation
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Fix Package Structure Before Running

Because `server.py` and `webhook_server.py` import `from tools import ai_tools, notion_tools`, and `ai_tools.py` imports `from schemas.github_events import ...`, organize the files into packages locally before running:

```bash
mkdir -p tools schemas
touch tools/__init__.py schemas/__init__.py
mv ai_tools.py notion_tools.py tools/
mv github_events.py schemas/
```

*(Alternatively, update the imports in `server.py`, `webhook_server.py`, and `ai_tools.py` to top-level imports.)*

### 3. Configure Environment Variables

```bash
cp .env.example .env
```

Set the values in `.env`:

- `ANTHROPIC_API_KEY`: Anthropic API key
- `NOTION_TOKEN`: Notion internal integration token
- `NOTION_TASKS_DB_ID`: Notion Tasks database ID
- `NOTION_DEPLOYMENTS_DB_ID`: Notion Deployments database ID
- `NOTION_INCIDENTS_DB_ID`: Notion Incidents database ID
- `NOTION_DIGEST_DB_ID`: Notion AI Digest database ID
- `GITHUB_WEBHOOK_SECRET`: Strong random secret for GitHub HMAC-SHA256 signature verification

### 4. Create the 4 Notion Databases

Create 4 databases in Notion and share each one with your Notion integration. Copy each database ID from its URL (`https://notion.so/YOUR-WORKSPACE/[THIS-IS-THE-DB-ID]?v=...`).

**Tasks DB**

```text
Name       -> Title
Priority   -> Select: High, Medium, Low
Category   -> Select: Bug, Feature, Chore, Deploy
Status     -> Select: To Do, In Progress, Done, Blocked
Source     -> Text
Created    -> Date
```

**Deployments DB**

```text
Version      -> Title
Environment  -> Select: Production, Staging, Dev
Status       -> Select: Success, Failed, Rollback
Commit SHA   -> Text
Repository   -> Text
Deployed At  -> Date
```

**Incidents DB**

```text
Title      -> Title
Severity   -> Select: P0, P1, P2
Status     -> Select: Open, Investigating, Resolved
Repository -> Text
Assignee   -> Text
Opened At  -> Date
```

**AI Digest DB**

```text
Date          -> Title
Standup       -> Rich Text
Commits Today -> Number
Tasks Closed  -> Number
```

### 5. Run the Servers

**Option A — As an MCP Server (for Claude Desktop):**

```bash
python server.py
```

Configure Claude Desktop using `claude_desktop_config.json` (e.g., `~/Library/Application Support/Claude/claude_desktop_config.json` on macOS):

```json
{
  "mcpServers": {
    "devops-brain": {
      "command": "python",
      "args": ["/absolute/path/to/NotionOps-AI-MCP-Powered-Engineering-Workflow-Automation/server.py"],
      "env": {
        "ANTHROPIC_API_KEY": "sk-ant-...",
        "NOTION_TOKEN": "secret_...",
        "NOTION_TASKS_DB_ID": "...",
        "NOTION_DEPLOYMENTS_DB_ID": "...",
        "NOTION_INCIDENTS_DB_ID": "...",
        "NOTION_DIGEST_DB_ID": "..."
      }
    }
  }
}
```

**Option B — As a FastAPI Webhook Server (for GitHub):**

```bash
uvicorn webhook_server:app --reload --port 8000
```

Configure GitHub Repository -> **Settings -> Webhooks -> Add webhook**:

- Payload URL: `https://<your-domain>/webhook/github`
- Content type: `application/json`
- Secret: same value as `GITHUB_WEBHOOK_SECRET`
- Events: Pushes, Pull requests, Issues

---

## Testing & Validation

Once imports are resolved and `.env` is configured with valid test credentials:

```bash
# Terminal 1: Start webhook server
uvicorn webhook_server:app --reload --port 8000

# Terminal 2: Run local simulation script
python test_simulate.py
```

`test_simulate.py` checks `GET /`, simulates a critical push, a PR opened event, and an issue opened event against `/webhook/simulate`, queries `GET /events`, and tests `POST /ask`. *(Execution was not independently run during this documentation review.)*

---

## Existing Screenshots & Demos

No screenshot or demo media files are present in the inspected repository. Once verified locally, capture screenshots of created Notion database pages and `test_simulate.py` output (with tokens redacted).

---

## Security Considerations

1. **Webhook Signature Verification:** Always set a strong `GITHUB_WEBHOOK_SECRET` and enforce fail-closed HMAC-SHA256 verification before exposing `webhook_server.py` beyond `localhost`.
2. **Endpoint Access Control:** Restrict `/webhook/simulate`, `/events`, `/tasks`, `/standup`, and `/ask` to trusted local networks or add authentication before any shared deployment.
3. **LLM Output Parsing:** Validate and sanitize JSON returned by Claude before persisting records to Notion.
4. **Secret Hygiene:** Keep `.env` and populated `claude_desktop_config.json` files outside version control.

---

## Troubleshooting

- **`ModuleNotFoundError: No module named 'tools'` or `'schemas'`:** Apply the directory layout fix in [Installation & Configuration](#2-fix-package-structure-before-running).
- **`json.JSONDecodeError` in `handle_push` / `analyze_commit`:** Claude may wrap JSON in markdown code fences (` ```json ... ``` `); inspect `/events` for `{"type": "error", ...}` entries.
- **Notion 400 / 404 errors:** Confirm each Notion database was explicitly shared with your integration and property names/select options match the schema tables above exactly.

---

## Known Limitations

- **Broken Default Imports:** `server.py` and `webhook_server.py` import `from tools import ai_tools, notion_tools`, and `ai_tools.py` imports `from schemas.github_events import ...`, while all three files sit at the repository root in commit `52ea680c90`. Running either entrypoint directly without reorganizing files or updating imports raises `ModuleNotFoundError`.
- **In-Memory Event Log:** `event_log` in `webhook_server.py` is an in-memory list capped at 50 entries and resets on restart.
- **Standup Commit Data Placeholder:** Both `server.py` (`generate_standup`) and `webhook_server.py` (`POST /standup`) pass `commits_data=[]` to `ai_tools.generate_standup`.
- **No Automated Unit Tests:** `test_simulate.py` requires a running FastAPI server plus live Anthropic and Notion credentials; there are no offline mocked `pytest` unit tests.

---

## Future Improvements

- Move `ai_tools.py` and `notion_tools.py` into `tools/` and `github_events.py` into `schemas/` (with `__init__.py` files), or switch to top-level imports.
- Fail closed in `verify_github_signature` when `GITHUB_WEBHOOK_SECRET` is unset unless an explicit `DEV_MODE=true` flag is enabled.
- Add `pytest` unit tests using mocked `AsyncClient` and `anthropic` clients.
- Wire APScheduler (`apscheduler` is already in `requirements.txt` but unused) for scheduled daily standup generation.

---

## Original Contributions & Upstream Attribution / License

- **Author:** Yash Sonawane (`yashsonawane25`).
- **License:** No `LICENSE` file is currently present in the repository. Add a `LICENSE` file (e.g., MIT) before distributing or accepting external contributions.
