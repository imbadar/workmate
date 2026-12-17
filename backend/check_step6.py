"""Run while the server is running:  python check_step6.py"""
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


def hired_project(title, skill):
    p = api.post("/projects", headers=auth(client), json={
        "title": title, "rawDescription": "A website where customers can order cakes online.",
        "requiredSkills": [skill], "totalBudget": 1000,
        "milestones": [step_data(1, 250), step_data(2, 500), step_data(3, 250)]}).json()["data"]
    api.post(f"/projects/{p['id']}/proposals", headers=auth(freelancer),
             json={"coverLetter": "Hello", "bidAmount": 1000, "estimatedDays": 10})
    pid = api.get(f"/projects/{p['id']}/proposals", headers=auth(client)).json()["data"][0]["id"]
    return api.post(f"/proposals/{pid}/accept", headers=auth(client)).json()["data"]


def wallet(token):
    return api.get("/wallet", headers=auth(token)).json()["data"]


def me(token):
    return api.get("/auth/me", headers=auth(token)).json()["data"]


def money_in_and_fund(project, step_id, amount):
    api.post(f"/projects/{project['id']}/deposit", headers=auth(client), json={"amount": amount})
    return api.post(f"/milestones/{step_id}/fund", headers=auth(client), json={})


WORK = {"submissionUrl": "https://github.com/demo/repo/pull/1"}


def submit(step_id):
    return api.post(f"/milestones/{step_id}/submit", headers=auth(freelancer), json=WORK)


def reject(step_id):
    return api.post(f"/milestones/{step_id}/reject", headers=auth(client), json={"reason": "This does not meet the acceptance criteria."})


def two_strikes(step_id):
    submit(step_id); reject(step_id); submit(step_id)
    return reject(step_id).json()["data"]


def latest_dispute(token):
    return api.get("/disputes", headers=auth(token)).json()["data"]


def ledger_types(token):
    return sorted(t["type"] for t in api.get("/wallet/transactions", headers=auth(token), params={"limit": 50}).json()["data"])


def past(step_id):
    from app.database import SessionLocal
    from app.models import Milestone
    with SessionLocal() as db:
        db.get(Milestone, step_id).due_date = datetime.now(timezone.utc) - timedelta(days=1)
        db.commit()


SKILL = f"Case{stamp}"
client = register("client")
freelancer = register("freelancer", tag="f", skills=["React"])
r1 = check("register reviewer 1", api.post("/auth/register", json=account(
    "reviewer", tag="1", inviteCode=config.REVIEWER_INVITE_CODE, skills=[SKILL])), 201)["data"]["token"]
r2 = check("register reviewer 2", api.post("/auth/register", json=account(
    "reviewer", tag="2", inviteCode=config.REVIEWER_INVITE_CODE, skills=[f"Other{stamp}"])), 201)["data"]["token"]

print("\n-- A: two strikes, release to freelancer, project completes --")
A = hired_project("Project A", SKILL)
a1, a2, a3 = [m["id"] for m in A["milestones"]]
money_in_and_fund(A, a1, 250); submit(a1); api.post(f"/milestones/{a1}/approve", headers=auth(client))
money_in_and_fund(A, a2, 500)
two_strikes(a2)
case = latest_dispute(r1)[0]
case_id = case["id"]
expect("case went to reviewer 1", case["status"] == "open" and case["triggerReason"] == "max_rejections_reached")
file = check("case file", api.get(f"/disputes/{case_id}", headers=auth(r1)), 200)["data"]
expect("case file has criteria, work link and both sides", file["milestone"]["submissionUrl"] and file["client"] and file["freelancer"])
check("outsider cannot open case file", api.get(f"/disputes/{case_id}", headers=auth(r2)), 403)
check("freelancer adds statement", api.patch(f"/disputes/{case_id}/statement", headers=auth(freelancer),
      json={"statement": "The checkout works; the client asked for new features."}), 200)
check("reviewer cannot add statement", api.patch(f"/disputes/{case_id}/statement", headers=auth(r1), json={"statement": "x"}), 403)
verdict = {"decision": "release_to_freelancer", "reviewerVerdictNotes": "The criteria were met; the extra requests were out of scope."}
check("verdict before review starts", api.post(f"/disputes/{case_id}/verdict", headers=auth(r1), json=verdict), 409)
check("other reviewer cannot take it", api.patch(f"/disputes/{case_id}/start-review", headers=auth(r2)), 409)
check("reviewer 1 starts review", api.patch(f"/disputes/{case_id}/start-review", headers=auth(r1)), 200)
check("statement after review started", api.patch(f"/disputes/{case_id}/statement", headers=auth(client), json={"statement": "late"}), 409)
check("client cannot give verdict", api.post(f"/disputes/{case_id}/verdict", headers=auth(client), json=verdict), 403)
check("other reviewer cannot give verdict", api.post(f"/disputes/{case_id}/verdict", headers=auth(r2), json=verdict), 403)
check("notes too short", api.post(f"/disputes/{case_id}/verdict", headers=auth(r1), json={**verdict, "reviewerVerdictNotes": "ok"}), 422)
check("decision pending is invalid", api.post(f"/disputes/{case_id}/verdict", headers=auth(r1), json={**verdict, "decision": "pending"}), 422)
before = wallet(freelancer)["walletBalance"]
done = check("verdict: release", api.post(f"/disputes/{case_id}/verdict", headers=auth(r1), json=verdict), 200)["data"]
expect("case resolved", done["status"] == "resolved" and done["decision"] == "release_to_freelancer" and done["resolvedAt"])
expect("freelancer paid 460 (500 minus 8%)", wallet(freelancer)["walletBalance"] - before == 460)
expect("step 2 approved", api.get(f"/milestones/{a2}", headers=auth(client)).json()["data"]["status"] == "approved")
check("verdict twice", api.post(f"/disputes/{case_id}/verdict", headers=auth(r1), json=verdict), 409)
check("fund step 3", money_in_and_fund(A, a3, 250), 200)
submit(a3); api.post(f"/milestones/{a3}/approve", headers=auth(client))
expect("project completed after last step", api.get(f"/projects/{A['id']}", headers=auth(client)).json()["data"]["status"] == "completed")

print("\n-- B: missed deadline, no work, refund --")
B = hired_project("Project B", SKILL)
b1 = B["milestones"][0]["id"]
money_in_and_fund(B, b1, 250)
past(b1)
check("client escalates", api.post(f"/milestones/{b1}/escalate", headers=auth(client), json={"statement": "Nothing was delivered."}), 201)
case_b = latest_dispute(r1)[0]["id"]
check("reviewer 1 starts review", api.patch(f"/disputes/{case_b}/start-review", headers=auth(r1)), 200)
check("release with no work", api.post(f"/disputes/{case_b}/verdict", headers=auth(r1), json=verdict), 409)
rate_before, client_before = me(freelancer)["onTimeRate"], wallet(client)
check("verdict: refund", api.post(f"/disputes/{case_b}/verdict", headers=auth(r1),
      json={"decision": "refund_to_client", "reviewerVerdictNotes": "No work was delivered before the deadline."}), 200)
after = wallet(client)
expect("client got 250 back (locked down, wallet up)", after["lockedBalance"] == client_before["lockedBalance"] - 250
       and after["walletBalance"] == client_before["walletBalance"] + 250)
expect("step refunded, project cancelled", api.get(f"/milestones/{b1}", headers=auth(client)).json()["data"]["status"] == "refunded"
       and api.get(f"/projects/{B['id']}", headers=auth(client)).json()["data"]["status"] == "cancelled")
expect("freelancer on-time rate dropped by 10", me(freelancer)["onTimeRate"] == rate_before - 10)
expect("ledger has dispute_refund", "dispute_refund" in ledger_types(client))

print("\n-- C: split 50/50 --")
C = hired_project("Project C", SKILL)
c1, c2 = C["milestones"][0]["id"], C["milestones"][1]["id"]
money_in_and_fund(C, c1, 250)
two_strikes(c1)
case_c = latest_dispute(r1)[0]["id"]
api.patch(f"/disputes/{case_c}/start-review", headers=auth(r1))
w_client, w_free = wallet(client)["walletBalance"], wallet(freelancer)["walletBalance"]
check("verdict: split", api.post(f"/disputes/{case_c}/verdict", headers=auth(r1), json={
      "decision": "split_50_50", "reviewerVerdictNotes": "Both sides are partly right; the work is half complete."}), 200)
expect("client received 125", wallet(client)["walletBalance"] - w_client == 125)
expect("freelancer received 115 (125 minus 8%)", wallet(freelancer)["walletBalance"] - w_free == 115)
expect("step approved; next step can be funded", money_in_and_fund(C, c2, 500).status_code == 200)

print("\n-- D: case nobody was assigned --")
D = hired_project("Project D", f"NoMatch{stamp}")
d1 = D["milestones"][0]["id"]
money_in_and_fund(D, d1, 250)
past(d1)
dispute = check("client escalates", api.post(f"/milestones/{d1}/escalate", headers=auth(client), json={"statement": "Late."}), 201)["data"]
expect("no reviewer assigned", dispute["reviewerId"] is None)
queue = [d["id"] for d in api.get("/disputes", headers=auth(r2)).json()["data"]]
expect("any reviewer sees it in the queue", dispute["id"] in queue)
taken = check("reviewer 2 takes it", api.patch(f"/disputes/{dispute['id']}/start-review", headers=auth(r2)), 200)["data"]
expect("now assigned to reviewer 2 and under review", taken["status"] == "under_review" and taken["reviewerId"] is not None)
check("reviewer 1 cannot take it now", api.patch(f"/disputes/{dispute['id']}/start-review", headers=auth(r1)), 409)

print(f"\n{sum(results)}/{len(results)} checks passed")
