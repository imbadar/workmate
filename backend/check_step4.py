"""Run while the server is running:  python check_step4.py"""
import time
from datetime import datetime, timedelta, timezone

import httpx

from app.core import config

api = httpx.Client(base_url="http://localhost:8000/api", timeout=20)
stamp = int(time.time())
results = []


def check(name, response, expected):
    ok = response.status_code == expected
    results.append(ok)
    print(("PASS" if ok else "FAIL"), f"{name} -> {response.status_code}")
    if not ok:
        print("     ", response.text)
        if response.status_code == 429:
            raise SystemExit("Rate limit reached. Restart the server and run this again.")
    return response.json()


def expect(name, condition):
    results.append(bool(condition))
    print(("PASS" if condition else "FAIL"), name)


def account(role, tag="", skills=("React", "Python"), **extra):
    return {"fullName": f"Demo {role} {tag}", "email": f"{role}{tag}{stamp}@example.com", "password": "Passw0rd!23",
            "role": role, "skills": list(skills), **extra}


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def register(role, **kw):
    return check(f"register {role} {kw.get('tag', '')}", api.post("/auth/register", json=account(role, **kw)), 201)["data"]["token"]


client = register("client")
a = register("freelancer", tag="a", skills=["React", "Python", "Node.js"])
b = register("freelancer", tag="b", skills=["Photoshop"])
c = register("freelancer", tag="c")

soon = lambda days: (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
project = check("publish project", api.post("/projects", headers=auth(client), json={
    "title": "Bakery website", "rawDescription": "A website where customers can order cakes online.",
    "requiredSkills": ["React", "Python", "Node.js", "PostgreSQL"], "totalBudget": 1000,
    "milestones": [{"stepOrder": i, "title": f"Step {i}", "deliverableCriteria": "Works as described",
                    "amount": amt, "dueDate": soon(7 * i)} for i, amt in ((1, 250), (2, 500), (3, 250))]}), 201)["data"]
path = f"/projects/{project['id']}"

pitch = check("AI pitch draft", api.post(path + "/proposals/draft-pitch", headers=auth(a)), 200)["data"]
expect("pitch has text", len(pitch["coverLetter"]) > 50)
check("client cannot apply", api.post(path + "/proposals", headers=auth(client),
      json={"coverLetter": "x", "bidAmount": 900, "estimatedDays": 5}), 403)

pa = check("A applies (bid 10% over)", api.post(path + "/proposals", headers=auth(a),
           json={"coverLetter": pitch["coverLetter"], "bidAmount": 1100, "estimatedDays": 14}), 201)["data"]
expect("A score is 84 (75% skills, 100 on time, bid 80)", pa["aiMatchScore"] == 84)
pb = check("B applies (bid under budget)", api.post(path + "/proposals", headers=auth(b),
           json={"coverLetter": "I can help.", "bidAmount": 900, "estimatedDays": 10}), 201)["data"]
expect("B score is 50 (no skills, 100 on time, bid 100)", pb["aiMatchScore"] == 50)
check("duplicate application", api.post(path + "/proposals", headers=auth(a),
      json={"coverLetter": "again", "bidAmount": 1000, "estimatedDays": 5}), 409)
check("bid below minimum", api.post(path + "/proposals", headers=auth(c),
      json={"coverLetter": "cheap", "bidAmount": 5, "estimatedDays": 5}), 422)

ranked = check("client sees ranked list", api.get(path + "/proposals", headers=auth(client)), 200)["data"]
expect("highest score first", [p["aiMatchScore"] for p in ranked] == [84, 50])
check("freelancer cannot see the list", api.get(path + "/proposals", headers=auth(a)), 403)
check("A sees own proposals", api.get("/proposals/mine", headers=auth(a)), 200)

check("shortlist A", api.patch(f"/proposals/{pa['id']}/shortlist", headers=auth(client)), 200)
hired = check("hire A", api.post(f"/proposals/{pa['id']}/accept", headers=auth(client)), 200)["data"]
expect("project in progress with A hired", hired["status"] == "in_progress" and hired["hiredFreelancerId"] == pa["freelancerId"])
expect("budget is now the bid", hired["totalBudget"] == 1100)
expect("steps rescaled to 275 / 550 / 275", [m["amount"] for m in hired["milestones"]] == [275, 550, 275])
expect("B's proposal was rejected", [p["status"] for p in api.get(path + "/proposals", headers=auth(client)).json()["data"]] == ["accepted", "rejected"])
check("accept again", api.post(f"/proposals/{pb['id']}/accept", headers=auth(client)), 409)
check("late application", api.post(path + "/proposals", headers=auth(c),
      json={"coverLetter": "late", "bidAmount": 900, "estimatedDays": 5}), 409)

print(f"\n{sum(results)}/{len(results)} checks passed")
