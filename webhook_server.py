#!/usr/bin/env python3
"""
FastAPI Webhook Server
Receives GitHub events and routes them through the MCP tool pipeline.
"""

import hashlib
import hmac
import json
import asyncio
from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from notion_client import AsyncClient

from config import NOTION_TOKEN, ANTHROPIC_API_KEY, DB_IDS, GITHUB_WEBHOOK_SECRET
from tools import ai_tools, notion_tools

app = FastAPI(title="DevOps Brain", description="AI-powered DevOps incident response")
notion = AsyncClient(auth=NOTION_TOKEN)

# In-memory event log for dashboard
event_log: list[dict] = []


def verify_github_signature(payload: bytes, signature: str) -> bool:
    if not GITHUB_WEBHOOK_SECRET:
        return True  # Skip verification in dev mode
    expected = "sha256=" + hmac.new(
        GITHUB_WEBHOOK_SECRET.encode(), payload, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


async def handle_push(payload: dict):
    repo = payload.get("repository", {}).get("name", "unknown")
    branch = payload.get("ref", "").replace("refs/heads/", "")
    commits = payload.get("commits", [])

    for commit in commits[:3]:  # Process up to 3 commits per push
        message = commit.get("message", "").split("\n")[0]  # First line only
        sha = commit.get("id", "")[:8]

        try:
            analyzed = await ai_tools.analyze_commit(message, repo, ANTHROPIC_API_KEY)

            task = await notion_tools.create_task(
                notion=notion,
                db_id=DB_IDS["tasks"],
                name=analyzed.task_name,
                priority=analyzed.priority,
                category=analyzed.category,
                summary=analyzed.summary,
                source=f"github-push/{repo}@{branch}",
            )

            log_entry = {
                "type": "push",
                "repo": repo,
                "branch": branch,
                "commit": sha,
                "message": message,
                "analyzed": analyzed.model_dump(),
                "notion_task": task,
                "incident": None,
            }

            if analyzed.severity in ("CRITICAL", "HIGH"):
                incident = await notion_tools.log_incident(
                    notion=notion,
                    db_id=DB_IDS["incidents"],
                    title=analyzed.task_name,
                    severity=analyzed.severity,
                    description=analyzed.summary,
                    repo=repo,
                )
                log_entry["incident"] = incident

            event_log.insert(0, log_entry)
            if len(event_log) > 50:
                event_log.pop()

        except Exception as e:
            event_log.insert(0, {"type": "error", "message": str(e), "commit": sha})


async def handle_pr(payload: dict):
    action = payload.get("action")
    if action not in ("opened", "reopened"):
        return

    pr = payload.get("pull_request", {})
    repo = payload.get("repository", {}).get("name", "unknown")

    analyzed = await ai_tools.analyze_pr(
        title=pr.get("title", ""),
        body=pr.get("body", ""),
        repo=repo,
        api_key=ANTHROPIC_API_KEY,
    )

    task = await notion_tools.create_task(
        notion=notion,
        db_id=DB_IDS["tasks"],
        name=analyzed.suggested_task,
        priority="High" if analyzed.risk_level == "High" else "Medium",
        category="Feature",
        summary=analyzed.summary,
        source=f"github-pr/{repo}#{pr.get('number')}",
        status="In Progress",
    )

    event_log.insert(0, {
        "type": "pr",
        "repo": repo,
        "pr_number": pr.get("number"),
        "title": pr.get("title"),
        "analyzed": analyzed.model_dump(),
        "notion_task": task,
    })


async def handle_issue(payload: dict):
    action = payload.get("action")
    if action != "opened":
        return

    issue = payload.get("issue", {})
    repo = payload.get("repository", {}).get("name", "unknown")

    analyzed = await ai_tools.analyze_issue(
        title=issue.get("title", ""),
        body=issue.get("body", ""),
        repo=repo,
        api_key=ANTHROPIC_API_KEY,
    )

    task = await notion_tools.create_task(
        notion=notion,
        db_id=DB_IDS["tasks"],
        name=analyzed.task_name,
        priority=analyzed.priority,
        category=analyzed.category,
        summary=analyzed.summary,
        source=f"github-issue/{repo}#{issue.get('number')}",
    )

    event_log.insert(0, {
        "type": "issue",
        "repo": repo,
        "issue_number": issue.get("number"),
        "title": issue.get("title"),
        "analyzed": analyzed.model_dump(),
        "notion_task": task,
    })


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return {"status": "DevOps Brain is running 🧠", "events_processed": len(event_log)}


@app.post("/webhook/github")
async def github_webhook(request: Request, background_tasks: BackgroundTasks):
    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")
    event_type = request.headers.get("X-GitHub-Event", "push")

    if GITHUB_WEBHOOK_SECRET and not verify_github_signature(body, signature):
        raise HTTPException(status_code=401, detail="Invalid signature")

    try:
        payload = json.loads(body)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    if event_type == "push":
        background_tasks.add_task(handle_push, payload)
    elif event_type == "pull_request":
        background_tasks.add_task(handle_pr, payload)
    elif event_type == "issues":
        background_tasks.add_task(handle_issue, payload)

    return JSONResponse({"status": "accepted", "event": event_type})


@app.post("/webhook/simulate")
async def simulate_webhook(request: Request, background_tasks: BackgroundTasks):
    """Simulate a GitHub push event for testing without real GitHub."""
    body = await request.json()
    event_type = body.get("event_type", "push")

    if event_type == "push":
        background_tasks.add_task(handle_push, body.get("payload", {}))
    elif event_type == "pr":
        background_tasks.add_task(handle_pr, body.get("payload", {}))
    elif event_type == "issue":
        background_tasks.add_task(handle_issue, body.get("payload", {}))

    return JSONResponse({"status": "simulated", "event": event_type})


@app.get("/events")
async def get_events():
    return {"events": event_log[:20], "total": len(event_log)}


@app.get("/tasks")
async def get_tasks():
    tasks = await notion_tools.get_open_tasks(notion, DB_IDS["tasks"])
    return {"tasks": tasks, "count": len(tasks)}


@app.post("/standup")
async def generate_standup():
    tasks = await notion_tools.get_open_tasks(notion, DB_IDS["tasks"])
    standup = await ai_tools.generate_standup(
        tasks_data=tasks,
        commits_data=[],
        api_key=ANTHROPIC_API_KEY,
    )
    stats = {"commits": len(event_log), "closed": sum(1 for t in tasks if t["status"] == "Done")}
    saved = await notion_tools.save_standup(notion, DB_IDS["digest"], standup, stats)
    return {"standup": standup, "notion_page": saved}


@app.post("/ask")
async def ask_project(request: Request):
    body = await request.json()
    question = body.get("question", "")
    if not question:
        raise HTTPException(status_code=400, detail="question field required")

    tasks = await notion_tools.get_open_tasks(notion, DB_IDS["tasks"])
    answer = await ai_tools.query_project(question, tasks, ANTHROPIC_API_KEY)
    return {"question": question, "answer": answer}
