#!/usr/bin/env python3
"""
DevOps Brain MCP Server
Exposes tools for analyzing GitHub events and syncing to Notion.
"""

import asyncio
import json
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
from notion_client import AsyncClient

from config import NOTION_TOKEN, ANTHROPIC_API_KEY, DB_IDS
from tools import ai_tools, notion_tools

app = Server("devops-brain")
notion = AsyncClient(auth=NOTION_TOKEN)


# ─── Tool Definitions ─────────────────────────────────────────────────────────

@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="analyze_commit",
            description="Analyze a GitHub commit message using AI. Returns task name, priority, category, summary, and severity.",
            inputSchema={
                "type": "object",
                "properties": {
                    "message": {"type": "string", "description": "The commit message"},
                    "repo":    {"type": "string", "description": "Repository name (e.g. 'project-api')"},
                },
                "required": ["message", "repo"],
            },
        ),
        Tool(
            name="analyze_pr",
            description="Analyze a GitHub Pull Request using AI. Returns summary, risk level, complexity, review checklist.",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "PR title"},
                    "body":  {"type": "string", "description": "PR description body"},
                    "repo":  {"type": "string", "description": "Repository name"},
                },
                "required": ["title", "repo"],
            },
        ),
        Tool(
            name="analyze_issue",
            description="Classify a GitHub issue using AI. Returns task name, priority, category, summary.",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Issue title"},
                    "body":  {"type": "string", "description": "Issue body"},
                    "repo":  {"type": "string", "description": "Repository name"},
                },
                "required": ["title", "repo"],
            },
        ),
        Tool(
            name="create_task",
            description="Create a task page in the Notion Tasks database.",
            inputSchema={
                "type": "object",
                "properties": {
                    "name":     {"type": "string"},
                    "priority": {"type": "string", "enum": ["High", "Medium", "Low"]},
                    "category": {"type": "string", "enum": ["Bug", "Feature", "Chore", "Deploy"]},
                    "summary":  {"type": "string"},
                    "source":   {"type": "string"},
                    "status":   {"type": "string", "enum": ["To Do", "In Progress", "Done", "Blocked"]},
                },
                "required": ["name", "priority", "category", "summary", "source"],
            },
        ),
        Tool(
            name="log_deployment",
            description="Log a deployment event to the Notion Deployments database.",
            inputSchema={
                "type": "object",
                "properties": {
                    "version":     {"type": "string", "description": "Version tag (e.g. v1.3.0)"},
                    "environment": {"type": "string", "enum": ["Production", "Staging", "Dev"]},
                    "status":      {"type": "string", "enum": ["Success", "Failed", "Rollback"]},
                    "commit_sha":  {"type": "string"},
                    "repo":        {"type": "string"},
                },
                "required": ["version", "environment", "status", "commit_sha", "repo"],
            },
        ),
        Tool(
            name="log_incident",
            description="Create a P0/P1 incident page in the Notion Incidents database.",
            inputSchema={
                "type": "object",
                "properties": {
                    "title":       {"type": "string"},
                    "severity":    {"type": "string", "enum": ["CRITICAL", "HIGH", "NORMAL"]},
                    "description": {"type": "string"},
                    "repo":        {"type": "string"},
                    "assignee":    {"type": "string"},
                },
                "required": ["title", "severity", "description", "repo"],
            },
        ),
        Tool(
            name="update_task_status",
            description="Update the status of an existing Notion task by page ID.",
            inputSchema={
                "type": "object",
                "properties": {
                    "page_id": {"type": "string", "description": "Notion page ID"},
                    "status":  {"type": "string", "enum": ["To Do", "In Progress", "Done", "Blocked"]},
                },
                "required": ["page_id", "status"],
            },
        ),
        Tool(
            name="get_open_tasks",
            description="Fetch all open and in-progress tasks from the Notion Tasks database.",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="generate_standup",
            description="Generate an AI daily standup report from current Notion task data and save it.",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="query_project",
            description="Ask a natural language question about the project and get an AI answer based on Notion data.",
            inputSchema={
                "type": "object",
                "properties": {
                    "question": {"type": "string", "description": "Your question about the project"},
                },
                "required": ["question"],
            },
        ),
        Tool(
            name="process_github_push",
            description="Full pipeline: analyze a GitHub push event, create task in Notion, log incident if critical.",
            inputSchema={
                "type": "object",
                "properties": {
                    "commit_message": {"type": "string"},
                    "commit_sha":     {"type": "string"},
                    "repo":           {"type": "string"},
                    "branch":         {"type": "string"},
                },
                "required": ["commit_message", "commit_sha", "repo", "branch"],
            },
        ),
    ]


# ─── Tool Handlers ────────────────────────────────────────────────────────────

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    try:
        result = await _dispatch(name, arguments)
        return [TextContent(type="text", text=json.dumps(result, indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e)}, indent=2))]


async def _dispatch(name: str, args: dict) -> dict:

    # ── AI Analysis Tools ──────────────────────────────────────────────────────
    if name == "analyze_commit":
        result = await ai_tools.analyze_commit(
            message=args["message"],
            repo=args["repo"],
            api_key=ANTHROPIC_API_KEY,
        )
        return result.model_dump()

    elif name == "analyze_pr":
        result = await ai_tools.analyze_pr(
            title=args["title"],
            body=args.get("body", ""),
            repo=args["repo"],
            api_key=ANTHROPIC_API_KEY,
        )
        return result.model_dump()

    elif name == "analyze_issue":
        result = await ai_tools.analyze_issue(
            title=args["title"],
            body=args.get("body", ""),
            repo=args["repo"],
            api_key=ANTHROPIC_API_KEY,
        )
        return result.model_dump()

    # ── Notion Write Tools ─────────────────────────────────────────────────────
    elif name == "create_task":
        return await notion_tools.create_task(
            notion=notion,
            db_id=DB_IDS["tasks"],
            name=args["name"],
            priority=args["priority"],
            category=args["category"],
            summary=args["summary"],
            source=args["source"],
            status=args.get("status", "To Do"),
        )

    elif name == "log_deployment":
        return await notion_tools.log_deployment(
            notion=notion,
            db_id=DB_IDS["deployments"],
            version=args["version"],
            environment=args["environment"],
            status=args["status"],
            commit_sha=args["commit_sha"],
            repo=args["repo"],
        )

    elif name == "log_incident":
        return await notion_tools.log_incident(
            notion=notion,
            db_id=DB_IDS["incidents"],
            title=args["title"],
            severity=args["severity"],
            description=args["description"],
            repo=args["repo"],
            assignee=args.get("assignee"),
        )

    elif name == "update_task_status":
        return await notion_tools.update_task_status(
            notion=notion,
            page_id=args["page_id"],
            status=args["status"],
        )

    # ── Notion Read Tools ──────────────────────────────────────────────────────
    elif name == "get_open_tasks":
        tasks = await notion_tools.get_open_tasks(notion, DB_IDS["tasks"])
        return {"tasks": tasks, "count": len(tasks)}

    # ── Intelligence Tools ─────────────────────────────────────────────────────
    elif name == "generate_standup":
        tasks = await notion_tools.get_open_tasks(notion, DB_IDS["tasks"])
        standup = await ai_tools.generate_standup(
            tasks_data=tasks,
            commits_data=[],
            api_key=ANTHROPIC_API_KEY,
        )
        stats = {
            "commits": 0,
            "closed": sum(1 for t in tasks if t["status"] == "Done"),
        }
        saved = await notion_tools.save_standup(notion, DB_IDS["digest"], standup, stats)
        return {"standup": standup, "notion_page": saved}

    elif name == "query_project":
        tasks = await notion_tools.get_open_tasks(notion, DB_IDS["tasks"])
        answer = await ai_tools.query_project(
            question=args["question"],
            tasks_data=tasks,
            api_key=ANTHROPIC_API_KEY,
        )
        return {"question": args["question"], "answer": answer}

    # ── Full Pipeline ──────────────────────────────────────────────────────────
    elif name == "process_github_push":
        # Step 1: AI analysis
        analyzed = await ai_tools.analyze_commit(
            message=args["commit_message"],
            repo=args["repo"],
            api_key=ANTHROPIC_API_KEY,
        )

        # Step 2: Create task in Notion
        task = await notion_tools.create_task(
            notion=notion,
            db_id=DB_IDS["tasks"],
            name=analyzed.task_name,
            priority=analyzed.priority,
            category=analyzed.category,
            summary=analyzed.summary,
            source=f"github-push/{args['repo']}@{args['branch']}",
        )

        result = {
            "analyzed": analyzed.model_dump(),
            "task_created": task,
            "incident_logged": None,
        }

        # Step 3: If critical, log incident
        if analyzed.severity in ("CRITICAL", "HIGH"):
            incident = await notion_tools.log_incident(
                notion=notion,
                db_id=DB_IDS["incidents"],
                title=analyzed.task_name,
                severity=analyzed.severity,
                description=analyzed.summary,
                repo=args["repo"],
            )
            result["incident_logged"] = incident

        return result

    else:
        raise ValueError(f"Unknown tool: {name}")


# ─── Entry Point ──────────────────────────────────────────────────────────────

async def main():
    async with stdio_server() as (read, write):
        await app.run(read, write, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
