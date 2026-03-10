#!/usr/bin/env python3
"""
Local test script — simulate GitHub events without needing a real webhook.
Run: python test_simulate.py
"""

import asyncio
import httpx

BASE_URL = "http://localhost:8000"

PUSH_PAYLOAD = {
    "event_type": "push",
    "payload": {
        "ref": "refs/heads/main",
        "repository": {"name": "project-api", "full_name": "yash/project-api", "html_url": ""},
        "commits": [
            {
                "id": "abc123def456",
                "message": "hotfix: null pointer exception in payment gateway causing transaction failures",
                "author": {"name": "Yash", "email": "yash@example.com"},
                "url": "",
                "timestamp": "2026-03-10T10:00:00Z"
            }
        ]
    }
}

PR_PAYLOAD = {
    "event_type": "pr",
    "payload": {
        "action": "opened",
        "pull_request": {
            "number": 42,
            "title": "feat: add Redis caching to product API",
            "body": "Adds Redis caching layer to product listing endpoint. Improves response time by ~30%. Includes cache invalidation on product updates.",
            "html_url": "https://github.com/yash/project-api/pull/42",
            "state": "open",
        },
        "repository": {"name": "project-api", "full_name": "yash/project-api", "html_url": ""}
    }
}

ISSUE_PAYLOAD = {
    "event_type": "issue",
    "payload": {
        "action": "opened",
        "issue": {
            "number": 15,
            "title": "Login API returns 500 on expired JWT tokens",
            "body": "When a user sends a request with an expired JWT, the API crashes with a 500 instead of returning 401 Unauthorized.",
            "html_url": "https://github.com/yash/project-api/issues/15",
            "state": "open",
        },
        "repository": {"name": "project-api", "full_name": "yash/project-api", "html_url": ""}
    }
}


async def test_all():
    async with httpx.AsyncClient(timeout=30) as client:
        print("🧠 DevOps Brain — Local Test Runner\n" + "=" * 40)

        # Health check
        r = await client.get(f"{BASE_URL}/")
        print(f"✅ Health: {r.json()}\n")

        # Test push event (CRITICAL - should trigger incident)
        print("📤 Simulating CRITICAL push event...")
        r = await client.post(f"{BASE_URL}/webhook/simulate", json=PUSH_PAYLOAD)
        print(f"   Response: {r.json()}")
        await asyncio.sleep(3)  # Wait for background task

        # Test PR event
        print("\n📤 Simulating PR opened event...")
        r = await client.post(f"{BASE_URL}/webhook/simulate", json=PR_PAYLOAD)
        print(f"   Response: {r.json()}")
        await asyncio.sleep(3)

        # Test issue event
        print("\n📤 Simulating issue opened event...")
        r = await client.post(f"{BASE_URL}/webhook/simulate", json=ISSUE_PAYLOAD)
        print(f"   Response: {r.json()}")
        await asyncio.sleep(3)

        # Check event log
        print("\n📋 Event log:")
        r = await client.get(f"{BASE_URL}/events")
        events = r.json()["events"]
        for e in events[:3]:
            print(f"   [{e['type'].upper()}] {e.get('repo')} — {e.get('message') or e.get('title')}")

        # Ask a question
        print("\n🤖 Querying project...")
        r = await client.post(f"{BASE_URL}/ask", json={"question": "What are the highest priority tasks right now?"})
        print(f"   Answer: {r.json()['answer']}")

        print("\n✅ All tests complete. Check your Notion dashboard!")


if __name__ == "__main__":
    asyncio.run(test_all())
