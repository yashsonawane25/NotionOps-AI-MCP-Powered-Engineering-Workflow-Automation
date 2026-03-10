import os
from dotenv import load_dotenv

load_dotenv()

NOTION_TOKEN = os.getenv("NOTION_TOKEN", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# Notion Database IDs - set these after creating DBs in Notion
DB_IDS = {
    "tasks":       os.getenv("NOTION_TASKS_DB_ID", ""),
    "deployments": os.getenv("NOTION_DEPLOYMENTS_DB_ID", ""),
    "incidents":   os.getenv("NOTION_INCIDENTS_DB_ID", ""),
    "digest":      os.getenv("NOTION_DIGEST_DB_ID", ""),
}

GITHUB_WEBHOOK_SECRET = os.getenv("GITHUB_WEBHOOK_SECRET", "")
