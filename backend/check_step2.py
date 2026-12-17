"""Run while the server is running:  python check_step2.py"""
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


client = check("register client", api.post("/auth/register", json=account("client")), 201)
freelancer = check("register freelancer", api.post("/auth/register", json=account("freelancer")), 201)
check("reviewer with wrong code", api.post("/auth/register", json=account("reviewer", inviteCode="nope")), 403)
check("register reviewer", api.post("/auth/register",
      json=account("reviewer", inviteCode=config.REVIEWER_INVITE_CODE)), 201)
check("duplicate email", api.post("/auth/register", json=account("client")), 409)
login = check("login", api.post("/auth/login",
              json={"email": f"client{stamp}@example.com", "password": "Passw0rd!23"}), 200)
check("wrong password", api.post("/auth/login",
      json={"email": f"client{stamp}@example.com", "password": "wrong-pass"}), 401)

token = login["data"]["token"]
check("current user", api.get("/auth/me", headers=auth(token)), 200)
check("no token", api.get("/auth/me"), 401)
check("client opens client dashboard", api.get("/dashboard/client", headers=auth(token)), 200)
check("freelancer blocked from it",
      api.get("/dashboard/client", headers=auth(freelancer["data"]["token"])), 403)
check("update skills", api.patch("/users/me", headers=auth(token), json={"skills": ["Node", "node"]}), 200)

print(f"\n{sum(results)}/{len(results)} checks passed")
