import json
import anthropic
from schemas.github_events import AnalyzedCommit, AnalyzedPR, AnalyzedIssue

_client = None


def get_client(api_key: str) -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=api_key)
    return _client


async def analyze_commit(message: str, repo: str, api_key: str) -> AnalyzedCommit:
    """Use Claude to analyze a commit message and extract structured task data."""
    client = get_client(api_key)

    prompt = f"""Analyze this GitHub commit and return ONLY a JSON object. No markdown, no explanation.

Repository: {repo}
Commit message: {message}

Return this exact JSON structure:
{{
  "task_name": "short actionable task name (max 60 chars)",
  "priority": "High or Medium or Low",
  "category": "Bug or Feature or Chore or Deploy",
  "summary": "1-2 sentence explanation of what changed and why it matters",
  "severity": "CRITICAL or HIGH or NORMAL",
  "source": "github-push"
}}

Severity rules:
- CRITICAL: keywords like hotfix, critical, urgent, payment, auth, security, crash, null pointer, production
- HIGH: bug fix, error, failure, broken, regression
- NORMAL: everything else"""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=512,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = response.content[0].text.strip()
    data = json.loads(raw)
    return AnalyzedCommit(**data)


async def analyze_pr(title: str, body: str, repo: str, api_key: str) -> AnalyzedPR:
    """Use Claude to analyze a pull request."""
    client = get_client(api_key)

    prompt = f"""Analyze this GitHub Pull Request and return ONLY a JSON object. No markdown, no explanation.

Repository: {repo}
PR Title: {title}
PR Description: {body or "No description provided"}

Return this exact JSON structure:
{{
  "summary": "2-3 sentence plain-English summary of what this PR does",
  "risk_level": "High or Medium or Low",
  "complexity": "High or Medium or Low",
  "review_checklist": ["item 1", "item 2", "item 3"],
  "suggested_task": "short task name for tracking this PR"
}}

Risk rules:
- High: touches auth, payment, database migrations, security, config files
- Medium: new features, significant refactors
- Low: docs, tests, minor fixes"""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = response.content[0].text.strip()
    data = json.loads(raw)
    return AnalyzedPR(**data)


async def analyze_issue(title: str, body: str, repo: str, api_key: str) -> AnalyzedIssue:
    """Use Claude to classify a GitHub issue."""
    client = get_client(api_key)

    prompt = f"""Analyze this GitHub issue and return ONLY a JSON object. No markdown, no explanation.

Repository: {repo}
Issue Title: {title}
Issue Body: {body or "No body provided"}

Return this exact JSON structure:
{{
  "task_name": "short actionable task name (max 60 chars)",
  "priority": "High or Medium or Low",
  "category": "Bug or Feature or Chore",
  "summary": "1-2 sentence explanation of what needs to be done"
}}"""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = response.content[0].text.strip()
    data = json.loads(raw)
    return AnalyzedIssue(**data)


async def generate_standup(tasks_data: list, commits_data: list, api_key: str) -> str:
    """Generate a daily standup report from Notion data."""
    client = get_client(api_key)

    prompt = f"""Generate a concise daily standup report for a dev team based on this data.

Recent Tasks:
{json.dumps(tasks_data, indent=2)}

Recent Commits:
{json.dumps(commits_data, indent=2)}

Write a professional standup in this format:
✅ Completed:
• [list items]

🔄 In Progress:
• [list items]

🚧 Blocked / Needs Attention:
• [list items or "None"]

📊 Stats:
• X commits today
• X tasks closed
• X tasks in progress

Keep it concise and actionable. Use real data from above."""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}]
    )

    return response.content[0].text.strip()


async def query_project(question: str, tasks_data: list, api_key: str) -> str:
    """Answer a natural language question about the project using Notion data."""
    client = get_client(api_key)

    prompt = f"""You are a DevOps assistant with access to the project's task database.

Current project data:
{json.dumps(tasks_data, indent=2)}

User question: {question}

Answer concisely and factually based only on the data above. If the answer isn't in the data, say so."""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}]
    )

    return response.content[0].text.strip()
