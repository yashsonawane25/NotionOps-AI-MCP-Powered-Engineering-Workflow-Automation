from datetime import datetime, timezone
from typing import Optional
from notion_client import AsyncClient


async def create_task(
    notion: AsyncClient,
    db_id: str,
    name: str,
    priority: str,
    category: str,
    summary: str,
    source: str,
    status: str = "To Do",
) -> dict:
    """Create a task page in the Notion Tasks database."""
    page = await notion.pages.create(
        parent={"database_id": db_id},
        icon={"type": "emoji", "emoji": _category_emoji(category)},
        properties={
            "Name":     {"title": [{"text": {"content": name}}]},
            "Priority": {"select": {"name": priority}},
            "Category": {"select": {"name": category}},
            "Status":   {"select": {"name": status}},
            "Source":   {"rich_text": [{"text": {"content": source}}]},
            "Created":  {"date": {"start": datetime.now(timezone.utc).isoformat()}},
        },
        children=[
            {
                "object": "block",
                "type": "callout",
                "callout": {
                    "rich_text": [{"text": {"content": summary}}],
                    "icon": {"type": "emoji", "emoji": "🤖"},
                    "color": "gray_background",
                },
            }
        ],
    )
    return {"id": page["id"], "url": page["url"]}


async def log_deployment(
    notion: AsyncClient,
    db_id: str,
    version: str,
    environment: str,
    status: str,
    commit_sha: str,
    repo: str,
) -> dict:
    """Add a deployment entry to the Notion Deployments database."""
    page = await notion.pages.create(
        parent={"database_id": db_id},
        icon={"type": "emoji", "emoji": "🚀" if status == "Success" else "❌"},
        properties={
            "Version":     {"title": [{"text": {"content": version}}]},
            "Environment": {"select": {"name": environment}},
            "Status":      {"select": {"name": status}},
            "Commit SHA":  {"rich_text": [{"text": {"content": commit_sha[:8]}}]},
            "Repository":  {"rich_text": [{"text": {"content": repo}}]},
            "Deployed At": {"date": {"start": datetime.now(timezone.utc).isoformat()}},
        },
    )
    return {"id": page["id"], "url": page["url"]}


async def log_incident(
    notion: AsyncClient,
    db_id: str,
    title: str,
    severity: str,
    description: str,
    repo: str,
    assignee: Optional[str] = None,
) -> dict:
    """Create a P0/P1 incident page in the Notion Incidents database."""
    sev_map = {"CRITICAL": "P0", "HIGH": "P1", "NORMAL": "P2"}
    sev_label = sev_map.get(severity, "P2")

    page = await notion.pages.create(
        parent={"database_id": db_id},
        icon={"type": "emoji", "emoji": "🚨"},
        cover={
            "type": "external",
            "external": {"url": "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=1200"},
        },
        properties={
            "Title":      {"title": [{"text": {"content": f"[{sev_label}] {title}"}}]},
            "Severity":   {"select": {"name": sev_label}},
            "Status":     {"select": {"name": "Open"}},
            "Repository": {"rich_text": [{"text": {"content": repo}}]},
            "Assignee":   {"rich_text": [{"text": {"content": assignee or "Unassigned"}}]},
            "Opened At":  {"date": {"start": datetime.now(timezone.utc).isoformat()}},
        },
        children=[
            {
                "object": "block",
                "type": "heading_2",
                "heading_2": {"rich_text": [{"text": {"content": "Incident Description"}}]},
            },
            {
                "object": "block",
                "type": "paragraph",
                "paragraph": {"rich_text": [{"text": {"content": description}}]},
            },
            {
                "object": "block",
                "type": "heading_2",
                "heading_2": {"rich_text": [{"text": {"content": "Investigation Notes"}}]},
            },
            {
                "object": "block",
                "type": "paragraph",
                "paragraph": {"rich_text": [{"text": {"content": "Add investigation notes here..."}}]},
            },
        ],
    )
    return {"id": page["id"], "url": page["url"], "severity": sev_label}


async def update_task_status(
    notion: AsyncClient,
    page_id: str,
    status: str,
) -> dict:
    """Update the status of an existing Notion task page."""
    page = await notion.pages.update(
        page_id=page_id,
        properties={"Status": {"select": {"name": status}}},
    )
    return {"id": page["id"], "status": status}


async def get_open_tasks(notion: AsyncClient, db_id: str) -> list:
    """Fetch all open/in-progress tasks from the Notion Tasks database."""
    response = await notion.databases.query(
        database_id=db_id,
        filter={
            "or": [
                {"property": "Status", "select": {"equals": "To Do"}},
                {"property": "Status", "select": {"equals": "In Progress"}},
            ]
        },
        sorts=[{"property": "Created", "direction": "descending"}],
        page_size=20,
    )
    tasks = []
    for page in response.get("results", []):
        props = page["properties"]
        tasks.append({
            "id": page["id"],
            "name": _get_title(props.get("Name")),
            "status": _get_select(props.get("Status")),
            "priority": _get_select(props.get("Priority")),
            "category": _get_select(props.get("Category")),
            "source": _get_rich_text(props.get("Source")),
        })
    return tasks


async def save_standup(notion: AsyncClient, db_id: str, content: str, stats: dict) -> dict:
    """Save AI-generated standup to the Notion Digest database."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    page = await notion.pages.create(
        parent={"database_id": db_id},
        icon={"type": "emoji", "emoji": "📋"},
        properties={
            "Date":           {"title": [{"text": {"content": today}}]},
            "Commits Today":  {"number": stats.get("commits", 0)},
            "Tasks Closed":   {"number": stats.get("closed", 0)},
        },
        children=[
            {
                "object": "block",
                "type": "heading_1",
                "heading_1": {"rich_text": [{"text": {"content": f"🤖 AI Standup — {today}"}}]},
            },
            {
                "object": "block",
                "type": "paragraph",
                "paragraph": {"rich_text": [{"text": {"content": content}}]},
            },
        ],
    )
    return {"id": page["id"], "url": page["url"], "date": today}


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _category_emoji(category: str) -> str:
    return {"Bug": "🐛", "Feature": "✨", "Chore": "🔧", "Deploy": "🚀"}.get(category, "📌")


def _get_title(prop) -> str:
    try:
        return prop["title"][0]["text"]["content"]
    except Exception:
        return ""


def _get_select(prop) -> str:
    try:
        return prop["select"]["name"]
    except Exception:
        return ""


def _get_rich_text(prop) -> str:
    try:
        return prop["rich_text"][0]["text"]["content"]
    except Exception:
        return ""
