# WorkMate: viva notes

## One-minute summary
Clients post projects; an AI planner splits them into 3-4 paid steps. Freelancers apply with an AI match score.
Money for each step is locked before work starts and is released only on approval (minus an 8% fee).
After two rejections, or a missed deadline, a Quality Reviewer decides. Everything is simulated money.

## Architecture
```text
React SPA (port 5173)  --/api-->  Vite proxy  -->  FastAPI (port 8000)  -->  PostgreSQL
 pages, hooks, state                               routers -> services -> models (SQLAlchemy)
 AuthContext (JWT)                                  middleware: log, headers, rate limit, auth, roles
```
- **routers/**: URLs and permission checks. **services/**: business rules (planner, matching, wallet, disputes). **models.py**: 6 tables. **schemas.py**: what is accepted and returned.

## Feature -> where it lives
| Feature | Backend | Frontend |
|---|---|---|
| Register, login, roles | routers/auth.py, core/security.py, core/deps.py | context/AuthContext.jsx, ProtectedRoute.jsx |
| AI planner | services/planner.py (LLM or fallback) | pages/client/NewProject.jsx |
| Match score | services/matching.py | pages/client/ProjectDetail.jsx, freelancer/ProjectView.jsx |
| Hiring and rescaling | routers/proposals.py (accept) | ProjectDetail.jsx |
| Wallet, fee, ledger | services/wallet.py, routers/milestones.py, routers/wallet.py | StepCard.jsx, shared/Wallet.jsx |
| Two strikes and disputes | routers/milestones.py (reject, escalate), services/disputes.py | StepCard.jsx, shared/DisputeCase.jsx |
| Verdicts | routers/disputes.py, services/disputes.py (execute_verdict) | reviewer/ReviewerActions.jsx |

## Rules worth knowing
- Step N+1 cannot be funded before step N is approved.
- Fee: 8% of the released amount, rounded to cents. Ledger rows are never changed.
- Match score = 50% skills + 30% on-time rate + 20% bid score.
- 1st rejection -> revision requested. 2nd rejection -> dispute, Reviewer chosen by shared skills then fewest open cases.
- Verdicts: release (pay minus fee), split (half back, half paid minus fee), refund (all back, step refunded, project cancelled, Freelancer on-time rate -10).

## Likely questions
1. **Why FastAPI and PostgreSQL?** Typed validation with Pydantic, automatic API docs, and a relational database suits money and foreign keys.
2. **How is a password stored?** Only a bcrypt hash. A JWT proves who you are for 24 hours.
3. **What stops a Freelancer opening the Client page?** The React route guard is for usability; the real check is the backend (403).
4. **How do you prevent paying twice?** Row locks (SELECT ... FOR UPDATE) plus a status check inside one transaction. The checks click Approve twice at once.
5. **Why NUMERIC and not float for money?** Floats cause rounding errors. NUMERIC(12,2) and Decimal are exact.
6. **What if the AI is down?** The built-in planner produces a plan, so the Client is never blocked. Python calculates the amounts either way.
7. **What is in the ledger?** deposit, step_lock, step_release, platform_fee, dispute_refund. It is append-only.
8. **How does the frontend call the API?** One module (api/client.js) adds the token and reads the standard error format.
9. **Why a proxy?** The browser only talks to port 5173, so there are no CORS problems in development.
10. **What is not production-ready?** See limitations.

## Honest limitations
- Money is simulated; there is no payment gateway or withdrawal.
- No live updates: pages reload after your actions or with the Refresh button.
- Rate limiting is in memory (resets on restart, one server only).
- Tables are created with create_all, not database migrations.
- The login token is kept in the browser's localStorage.
- Work is delivered as links; there is no file hosting.

## Differences from Assignment 3 (say these if asked)
- Fallback planner instead of a 502 error when the AI fails.
- Milestones have revision_feedback and a refunded status.
- IDs are UUIDs; money is NUMERIC; arrays are PostgreSQL ARRAY.
- Deposits are recorded against a project. Freelancer wallet shows a pending amount.
- A Reviewer can open an unassigned case file before taking it.
- Split with an odd cent: the extra cent goes to the Client.
- Request body limit 100 KB; development rate limit raised to 1000.

## Seven-minute demo script
1. Log in as the Client, open **New project**, generate a plan, edit a step, publish.
2. As the Freelancer (second browser), open **Find work**, draft a pitch, send a proposal; show the match score.
3. As the Client, shortlist and hire; show the rescaled amounts. Add funds and lock Step 1.
4. As the Freelancer, submit a link. As the Client, request a revision, then approve; show the wallet and ledger.
5. Reject Step 2 twice. Show the dispute, both statements, and as the Reviewer, take the case and give a split verdict.
6. Show **http://localhost:8000/docs** and one check run (`python check_step6.py`).

## Final submission checklist
- [ ] Scope and team details (from Assignment 3, with the differences above)
- [ ] REST design (screenshots of /docs, grouped by router)
- [ ] Data design (the schema diagram; mention UUIDs and NUMERIC)
- [ ] UI screenshots: login, register, client dashboard, new project (plan), project detail with proposals, step actions, wallet, find work, proposal form, my work, dispute case, reviewer verdict
- [ ] GitHub repository link (no .env, no venv, no node_modules)
- [ ] Practise the demo once without notes
