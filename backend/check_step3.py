"""Run while the server is running:  python check_step3.py"""
import time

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


def account(role, **extra):
    return {"fullName": f"Demo {role}", "email": f"{role}{stamp}@example.com", "password": "Passw0rd!23",
            "role": role, "skills": ["React", "Python"], **extra}


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def register(role):
    return check(f"register {role}", api.post("/auth/register", json=account(role)), 201)["data"]["token"]


client = register("client")
freelancer = register("freelancer")
idea = {"title": "Online bakery store", "totalBudget": 500,
        "rawDescription": "I need a React website with a database where customers order cakes online."}

plan = check("AI plan", api.post("/projects/ai-plan", headers=auth(client), json=idea), 200)["data"]
print("      source:", plan["source"], "| skills:", ", ".join(plan["requiredSkills"]))
for step in plan["milestones"]:
    print(f"      step {step['stepOrder']}: {step['title']} = {step['amount']}")
check("freelancer cannot use planner", api.post("/projects/ai-plan", headers=auth(freelancer), json=idea), 403)

new = {**idea, "aiSummary": plan["aiSummary"], "requiredSkills": plan["requiredSkills"],
       "milestones": plan["milestones"]}
check("wrong total rejected", api.post("/projects", headers=auth(client), json={**new, "totalBudget": 999}), 422)
project = check("publish project", api.post("/projects", headers=auth(client), json=new), 201)["data"]
path = f"/projects/{project['id']}"

check("freelancer browses", api.get("/projects", headers=auth(freelancer), params={"skill": "react"}), 200)
check("client's own projects", api.get("/projects/mine", headers=auth(client)), 200)
check("project details", api.get(path, headers=auth(freelancer)), 200)
check("steps hidden from outsider", api.get(path + "/milestones", headers=auth(freelancer)), 403)
check("owner sees steps", api.get(path + "/milestones", headers=auth(client)), 200)
check("cancel project", api.patch(path + "/cancel", headers=auth(client)), 200)
check("cannot cancel twice", api.patch(path + "/cancel", headers=auth(client)), 409)

print(f"\n{sum(results)}/{len(results)} checks passed")
