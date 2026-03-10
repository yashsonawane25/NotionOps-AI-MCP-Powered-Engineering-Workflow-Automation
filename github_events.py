from pydantic import BaseModel
from typing import Optional, List


class CommitAuthor(BaseModel):
    name: str
    email: str


class Commit(BaseModel):
    id: str
    message: str
    author: CommitAuthor
    url: str
    timestamp: Optional[str] = None


class Repository(BaseModel):
    name: str
    full_name: str
    html_url: str


class PushEvent(BaseModel):
    ref: str
    repository: Repository
    commits: List[Commit]
    pusher: Optional[dict] = None


class PullRequest(BaseModel):
    number: int
    title: str
    body: Optional[str] = ""
    html_url: str
    state: str
    user: Optional[dict] = None


class PREvent(BaseModel):
    action: str
    pull_request: PullRequest
    repository: Repository


class Issue(BaseModel):
    number: int
    title: str
    body: Optional[str] = ""
    html_url: str
    state: str


class IssueEvent(BaseModel):
    action: str
    issue: Issue
    repository: Repository


class AnalyzedCommit(BaseModel):
    task_name: str
    priority: str        # High / Medium / Low
    category: str        # Bug / Feature / Chore / Deploy
    summary: str
    severity: str        # CRITICAL / HIGH / NORMAL
    source: str


class AnalyzedPR(BaseModel):
    summary: str
    risk_level: str      # High / Medium / Low
    complexity: str      # High / Medium / Low
    review_checklist: List[str]
    suggested_task: str


class AnalyzedIssue(BaseModel):
    task_name: str
    priority: str
    category: str
    summary: str
