"""Run while the server is running:  python check_step5.py"""
import threading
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


def step_data(i, amount):
    return {"stepOrder": i, "title": f"Step {i}", "deliverableCriteria": "Works as described",
            "amount": amount, "dueDate": (datetime.now(timezone.utc) + timedelta(days=7 * i)).isoformat()}


def hired_project(title):
    """Publish a 1000 project (250/500/250), let the freelancer apply at 1000 and hire them."""
    p = api.post("/projects", headers=auth(client), json={
        "title": title, "rawDescription": "A website where customers can order cakes online.",
        "requiredSkills": [f"Case{stamp}"], "totalBudget": 1000,
        "milestones": [step_data(1, 250), step_data(2, 500), step_data(3, 250)]}).json()["data"]
    api.post(f"/projects/{p['id']}/proposals", headers=auth(freelancer),
             json={"coverLetter": "Hello", "bidAmount": 1000, "estimatedDays": 10})
    pid = api.get(f"/projects/{p['id']}/proposals", headers=auth(client)).json()["data"][0]["id"]
    return api.post(f"/proposals/{pid}/accept", headers=auth(client)).json()["data"]


def wallet(token):
    return api.get("/wallet", headers=auth(token)).json()["data"]


def set_due_date_in_past(step_id):
    from app.database import SessionLocal
    from app.models import Milestone
    with SessionLocal() as db:
        db.get(Milestone, step_id).due_date = datetime.now(timezone.utc) - timedelta(days=1)
        db.commit()


client = register("client")
freelancer = register("freelancer", tag="f", skills=["React"])
reviewer = check("register reviewer", api.post("/auth/register", json=account(
    "reviewer", inviteCode=config.REVIEWER_INVITE_CODE, skills=[f"Case{stamp}"])), 201)["data"]["token"]

project = hired_project("Bakery website")
s1, s2, s3 = [m["id"] for m in project["milestones"]]
path = f"/projects/{project['id']}"

print("\n-- money in --")
check("fund with empty wallet", api.post(f"/milestones/{s1}/fund", headers=auth(client), json={}), 409)
check("deposit 600", api.post(path + "/deposit", headers=auth(client), json={"amount": 600}), 200)
check("negative deposit", api.post(path + "/deposit", headers=auth(client), json={"amount": -5}), 422)
check("fund step 2 first", api.post(f"/milestones/{s2}/fund", headers=auth(client), json={}), 409)
check("freelancer cannot fund", api.post(f"/milestones/{s1}/fund", headers=auth(freelancer), json={}), 403)
check("fund step 1", api.post(f"/milestones/{s1}/fund", headers=auth(client), json={}), 200)
w = wallet(client)
expect("client wallet 350, locked 250", (w["walletBalance"], w["lockedBalance"]) == (350, 250))

print("\n-- delivery and approval --")
check("approve before submit", api.post(f"/milestones/{s1}/approve", headers=auth(client)), 409)
check("client cannot submit", api.post(f"/milestones/{s1}/submit", headers=auth(client),
      json={"submissionUrl": "https://github.com/demo/repo"}), 403)
check("bad URL", api.post(f"/milestones/{s1}/submit", headers=auth(freelancer), json={"submissionUrl": "not a url"}), 422)
check("submit step 1", api.post(f"/milestones/{s1}/submit", headers=auth(freelancer),
      json={"submissionUrl": "https://github.com/demo/repo", "submissionNotes": "Done"}), 200)

answers = []
def click_approve():
    answers.append(httpx.post(f"http://localhost:8000/api/milestones/{s1}/approve", headers=auth(client)).status_code)
threads = [threading.Thread(target=click_approve) for _ in range(2)]
[t.start() for t in threads]; [t.join() for t in threads]
expect("two simultaneous approvals: one 200, one 409", sorted(answers) == [200, 409])

w = wallet(freelancer)
expect("freelancer got 230 (250 minus 8% fee)", w["walletBalance"] == 230)
expect("client locked balance is back to 0", wallet(client)["lockedBalance"] == 0)
me = api.get("/auth/me", headers=auth(freelancer)).json()["data"]
expect("freelancer stats: 1 completed, 100% on time", (me["completedCount"], me["onTimeRate"]) == (1, 100))
types = sorted(t["type"] for t in api.get("/wallet/transactions", headers=auth(client)).json()["data"])
expect("client ledger has the 4 entries", types == ["deposit", "platform_fee", "step_lock", "step_release"])
fee = [t for t in api.get("/wallet/transactions", headers=auth(client)).json()["data"] if t["type"] == "step_release"][0]
expect("release entry: gross 250, fee 20, net 230", (fee["grossAmount"], fee["platformFee"], fee["netAmount"]) == (250, 20, 230))

print("\n-- two strikes --")
check("fund step 2 with 350 only", api.post(f"/milestones/{s2}/fund", headers=auth(client), json={}), 409)
check("deposit 200", api.post(path + "/deposit", headers=auth(client), json={"amount": 200}), 200)
check("fund step 2", api.post(f"/milestones/{s2}/fund", headers=auth(client), json={}), 200)
work = {"submissionUrl": "https://github.com/demo/repo/pull/2"}
check("submit step 2", api.post(f"/milestones/{s2}/submit", headers=auth(freelancer), json=work), 200)
check("short rejection reason", api.post(f"/milestones/{s2}/reject", headers=auth(client), json={"reason": "bad"}), 422)
first = check("first rejection", api.post(f"/milestones/{s2}/reject", headers=auth(client),
              json={"reason": "The checkout page does not work on mobile."}), 200)["data"]
expect("revision requested with feedback", first["status"] == "revision_requested" and "checkout" in first["revisionFeedback"])
check("freelancer resubmits", api.post(f"/milestones/{s2}/submit", headers=auth(freelancer), json=work), 200)
second = check("second rejection", api.post(f"/milestones/{s2}/reject", headers=auth(client),
               json={"reason": "Checkout still fails and the cart loses items."}), 200)["data"]
expect("step is disputed after 2 rejections", second["status"] == "disputed" and second["rejectionCount"] == 2)
expect("reviewer received the case", api.get("/dashboard/reviewer", headers=auth(reviewer)).json()["data"]["assigned"] == 1)
check("approve a disputed step", api.post(f"/milestones/{s2}/approve", headers=auth(client)), 409)
check("fund step 3 before step 2 is settled", api.post(f"/milestones/{s3}/fund", headers=auth(client), json={}), 409)
expect("freelancer pending amount is 500", wallet(freelancer)["pendingAmount"] == 500)

print("\n-- escalation --")
second_project = hired_project("Second project")
t1 = second_project["milestones"][0]["id"]
check("deposit for second project", api.post(f"/projects/{second_project['id']}/deposit", headers=auth(client), json={"amount": 300}), 200)
check("fund its step 1", api.post(f"/milestones/{t1}/fund", headers=auth(client), json={}), 200)
check("freelancer escalates too early", api.post(f"/milestones/{t1}/escalate", headers=auth(freelancer), json={"statement": "Please help"}), 409)
check("client escalates before due date", api.post(f"/milestones/{t1}/escalate", headers=auth(client), json={"statement": "Late"}), 409)
set_due_date_in_past(t1)
dispute = check("client escalates missed deadline", api.post(f"/milestones/{t1}/escalate", headers=auth(client),
                json={"statement": "The deadline passed and nothing was delivered."}), 201)["data"]
expect("reason is deadline_missed", dispute["triggerReason"] == "deadline_missed")
check("escalate twice", api.post(f"/milestones/{t1}/escalate", headers=auth(client), json={"statement": "again"}), 409)
expect("reviewer now has 2 cases", api.get("/dashboard/reviewer", headers=auth(reviewer)).json()["data"]["assigned"] == 2)

total = sum(wallet(client)[k] for k in ("walletBalance", "lockedBalance"))
expect("client money adds up: 1100 deposited - 250 released = 850", total == 850)
print(f"\n{sum(results)}/{len(results)} checks passed")
