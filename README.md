# 🧠 DevOps Brain MCP

> AI-powered DevOps assistant that turns GitHub events into structured Notion tasks, incidents, and standup reports — automatically.

## Architecture

```
GitHub Webhook  ──►  FastAPI Server  ──►  AI Analysis (Claude)  ──►  Notion DBs
                           │
                    MCP Server  ◄──── Claude Desktop / any MCP client
```

## MCP Tools Exposed

| Tool | Description |
|------|-------------|
| `analyze_commit` | AI-classify a commit → type, priority, severity |
| `analyze_pr` | AI-summarize a PR → risk, checklist, complexity |
| `analyze_issue` | AI-classify a GitHub issue |
| `create_task` | Write a task to Notion Tasks DB |
| `log_deployment` | Record a deployment to Notion Deployments DB |
| `log_incident` | Create a P0/P1 incident page |
| `update_task_status` | Change task status by Notion page ID |
| `get_open_tasks` | Fetch all active tasks from Notion |
| `generate_standup` | AI standup from current Notion data, saved to Digest DB |
| `query_project` | Natural language Q&A over project data |
| `process_github_push` | Full pipeline: analyze → create task → log incident if critical |

## Setup

### 1. Clone & Install

```bash
git clone <your-repo>
cd devops-brain-mcp
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Fill in your keys
```

### 3. Create Notion Databases

Create 4 databases in Notion and share them with your integration.

**Tasks DB**
```
Name       → Title
Priority   → Select: High, Medium, Low
Category   → Select: Bug, Feature, Chore, Deploy
Status     → Select: To Do, In Progress, Done, Blocked
Source     → Text
Created    → Date
```

**Deployments DB**
```
Version      → Title
Environment  → Select: Production, Staging, Dev
Status       → Select: Success, Failed, Rollback
Commit SHA   → Text
Repository   → Text
Deployed At  → Date
```

**Incidents DB**
```
Title      → Title
Severity   → Select: P0, P1, P2
Status     → Select: Open, Investigating, Resolved
Repository → Text
Assignee   → Text
Opened At  → Date
```

**AI Digest DB**
```
Date          → Title
Standup       → Rich Text
Commits Today → Number
Tasks Closed  → Number
```

Copy each DB ID from the URL:
`https://notion.so/YOUR-WORKSPACE/[THIS-IS-THE-DB-ID]?v=...`

### 4. Run

**As MCP Server (for Claude Desktop):**
```bash
python server.py
```

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "devops-brain": {
      "command": "python",
      "args": ["/absolute/path/to/server.py"],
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

**As Webhook Server (for GitHub):**
```bash
uvicorn webhook_server:app --reload --port 8000
```

### 5. Test Locally (No GitHub needed)

```bash
# In one terminal:
uvicorn webhook_server:app --reload --port 8000

# In another terminal:
python test_simulate.py
```

## GitHub Webhook Setup

1. Go to your repo → Settings → Webhooks → Add webhook
2. Payload URL: `https://your-server.com/webhook/github`
3. Content type: `application/json`
4. Events: Pushes, Pull requests, Issues
5. Add your `GITHUB_WEBHOOK_SECRET` to `.env`

## Using with Claude Desktop

Once configured, you can ask Claude:

- *"Process this commit: 'hotfix: payment gateway crash on null user'"*
- *"Generate today's standup"*
- *"What are our highest priority tasks?"*
- *"Log a successful deployment of v2.1.0 to production"*
- *"Create a P0 incident for the database connection issue"*

## Project Structure

```
devops-brain-mcp/
├── server.py              # MCP server entry point
├── webhook_server.py      # FastAPI GitHub webhook receiver
├── config.py              # Environment config
├── test_simulate.py       # Local test runner
├── tools/
│   ├── ai_tools.py        # Claude-powered analysis
│   └── notion_tools.py    # Notion CRUD operations
├── schemas/
│   └── github_events.py   # Pydantic data models
├── requirements.txt
├── .env.example
└── claude_desktop_config.json
```

## Tech Stack

- **MCP SDK** — Python MCP server framework
- **FastAPI** — Webhook receiver
- **Anthropic Claude** — AI analysis engine
- **Notion API** — Project brain / database
- **Pydantic** — Schema validation
