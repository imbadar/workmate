"""Creates demo accounts and two open projects, so a demo or viva can start immediately.
Run while the server is running:  python seed_demo.py   (safe to run more than once)"""
from datetime import datetime, timedelta, timezone

import httpx

from app.core import config

api = httpx.Client(base_url="http://localhost:8000/api", timeout=20)
PASSWORD = "Demo@12345"


def account(role, name, email, skills=(), **extra):
    login = api.post("/auth/login", json={"email": email, "password": PASSWORD})
    if login.status_code == 401:  # first run: create the account
        body = {"fullName": name, "email": email, "password": PASSWORD, "role": role, "skills": list(skills), **extra}
        login = api.post("/auth/register", json=body)
    if login.status_code == 429:
        raise SystemExit("Rate limit reached. Restart the backend (or set AUTH_RATE_LIMIT=50 in .env) and run again.")
    login.raise_for_status()
    return login.json()["data"]["token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


client = account("client", "Demo Client", "demo.client@example.com")
account("freelancer", "Demo Freelancer", "demo.freelancer@example.com",
        ["React", "Python", "Node.js", "PostgreSQL"], hourlyRate=25)
account("freelancer", "Second Freelancer", "demo.freelancer2@example.com", ["Figma", "UI/UX Design"], hourlyRate=18)
account("reviewer", "Demo Reviewer", "demo.reviewer@example.com", ["React", "Python", "UI/UX Design"],
        inviteCode=config.REVIEWER_INVITE_CODE)

if api.get("/projects/mine", headers=auth(client)).json()["total"] == 0:
    def steps(*parts):
        return [{"stepOrder": i, "title": t, "deliverableCriteria": c, "amount": a,
                 "dueDate": (datetime.now(timezone.utc) + timedelta(days=7 * i)).isoformat()}
                for i, (t, c, a) in enumerate(parts, 1)]

    projects = [
        {"title": "Online bakery store", "totalBudget": 600, "requiredSkills": ["React", "Node.js", "PostgreSQL"],
         "rawDescription": "A website where customers browse cakes, add them to a cart and order online.",
         "aiSummary": "Online bakery store with catalogue, cart and ordering.",
         "milestones": steps(("Design and plan", "Wireframes and data model shared as a link.", 100),
                             ("Backend and database", "Orders API with a PostgreSQL database in a repository.", 250),
                             ("Frontend and delivery", "Working site with checkout and a live demo link.", 250))},
        {"title": "Logo and brand kit", "totalBudget": 150, "requiredSkills": ["UI/UX Design", "Figma"],
         "rawDescription": "A simple modern logo and colour palette for a small coffee shop.",
         "aiSummary": "Logo and brand kit for a coffee shop.",
         "milestones": steps(("Concepts", "Three logo concepts as images.", 40),
                             ("Final logo", "Chosen logo refined and exported.", 60),
                             ("Brand kit", "Colours, fonts and usage guide in one PDF.", 50))},
    ]
    for project in projects:
        api.post("/projects", headers=auth(client), json=project).raise_for_status()
    first = api.get("/projects/mine", headers=auth(client)).json()["data"][0]["id"]
    api.post(f"/projects/{first}/deposit", headers=auth(client), json={"amount": 1000}).raise_for_status()

print(f"Demo accounts are ready. Password for all of them: {PASSWORD}")
for who in ("client", "freelancer", "freelancer2", "reviewer"):
    print(f"  demo.{who}@example.com")
