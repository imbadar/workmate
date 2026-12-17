# WorkMate

Smart AI-powered freelance and step-by-step project tracking platform.
React (Vite) + FastAPI + PostgreSQL. Three roles: Client, Freelancer, Quality Reviewer. No admin panel, no chat.

## Folder layout

```text
workmate/
├── backend/     FastAPI + SQLAlchemy + PostgreSQL (port 8000)
│   ├── app/     models, schemas, routers, services, core
│   ├── check_step*.py   end-to-end checks against a running server
│   └── seed_demo.py     demo accounts and projects
└── frontend/    React single page application (port 5173)
```

## First-time setup (Windows PowerShell)

```powershell
# 1. Database (once). Use the postgres password you chose when installing PostgreSQL
$psql = (Get-ChildItem "C:\Program Files\PostgreSQL\*\bin\psql.exe" | Select-Object -Last 1).FullName
& $psql -U postgres -h localhost -c "CREATE ROLE workmate_user LOGIN PASSWORD 'workmate_pass';"
& $psql -U postgres -h localhost -c "CREATE DATABASE workmate_db OWNER workmate_user;"

# 2. Backend
cd C:\Projects\workmate\backend
python -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env        # then edit .env: set JWT_SECRET and REVIEWER_INVITE_CODE

# 3. Frontend
cd C:\Projects\workmate\frontend
npm install
```

Make a random `JWT_SECRET` with: `python -c "import secrets; print(secrets.token_hex(32))"`

## Every day

Terminal 1 (backend):

```powershell
cd C:\Projects\workmate\backend
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --port 8000
```

Terminal 2 (frontend):

```powershell
cd C:\Projects\workmate\frontend
npm run dev
```

Open http://localhost:5173. API documentation: http://localhost:8000/docs

## Demo data

With the backend running, in a third terminal (backend folder, venv active):

```powershell
python seed_demo.py
```

Accounts (password `Demo@12345`): `demo.client@example.com`, `demo.freelancer@example.com`,
`demo.freelancer2@example.com`, `demo.reviewer@example.com`.

## Checks

With the backend running (restart it between runs if you see a 429 rate-limit message):

```powershell
python check_step2.py   # auth and roles
python check_step3.py   # AI planner and projects
python check_step4.py   # proposals, match score, hiring
python check_step5.py   # wallet, steps, fee, two strikes
python check_step6.py   # disputes and verdicts
```

## Settings (backend/.env)

| Name | Meaning |
|---|---|
| DATABASE_URL | PostgreSQL connection |
| JWT_SECRET, JWT_EXPIRE_MINUTES | Login tokens |
| REVIEWER_INVITE_CODE | Needed to register as a Reviewer |
| GENERAL_RATE_LIMIT, AUTH_RATE_LIMIT | Requests per 15 minutes per IP (design values: 100 and 10) |
| LLM_API_KEY, LLM_BASE_URL, LLM_MODEL | Optional AI provider (OpenAI-compatible). Empty = built-in planner |

## GitHub

```powershell
cd C:\Projects\workmate
git init
git add .
git status        # check that .env, venv and node_modules are NOT listed
git commit -m "WorkMate final project"
```

`.gitignore` already excludes `.env`, `venv/` and `node_modules/`. Never upload `.env`.

## Troubleshooting

- **Port already in use**: another program uses 8000 or 5173. Close it, or tell your mentor.
- **DATABASE_URL / connection refused**: PostgreSQL is not running (Services -> postgresql) or the password in `.env` is wrong.
- **Too many requests (429)**: restart the backend. While developing, set `GENERAL_RATE_LIMIT=1000` and `AUTH_RATE_LIMIT=50` in `.env`; before the viva you may set them back to 100 and 10.
- **Cannot run Activate.ps1**: run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned` first.
