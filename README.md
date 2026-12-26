# HireTrack AI

A web app that helps job seekers see how well their resume fits a job, and track every
application from wishlist to offer.

**Status: in progress.** Step 2 of 4 is done.

- [x] Project setup, database, signup, login and logout
- [x] Application pipeline on a Kanban board, with interview dates
- [ ] AI Resume Match: fit score, missing skills and three tailored bullet points
- [ ] Job-hunt dashboard and demo data

## The problem

Candidates often send the same resume to every job without knowing which skills each posting
expects. They track applications across scattered spreadsheets and notes. HireTrack AI puts both
jobs in one place, for students and professionals who are actively applying.

## How it is built

```mermaid
flowchart LR
  UI["React pages"] -->|"JSON + login token"| R["FastAPI routers"]
  R --> S["Services: the rules"]
  S --> M["SQLAlchemy models"] --> DB[("SQLite")]
  S -.->|planned| AI["AI client"] -.-> C["Claude API"]
```

| Layer | Technology |
| --- | --- |
| Frontend | React, Vite, React Query |
| Backend | FastAPI, SQLAlchemy |
| Database | SQLite |
| Login | JWT and bcrypt |
| AI (planned) | Claude API |

## Design decisions

- **Routers hold no rules.** They check the request and call a service, so the rules can be tested
  and changed in one place.
- **The backend protects the data.** Private endpoints check the login token themselves and never
  rely on the frontend to hide a page.
- **AI will sit behind one client.** Tests can then use a fake instead of the real model, and the
  API key never reaches the browser.

## What it will not do

It does not apply to jobs for you, scrape job boards, or read your email or calendar.

## Known limits

- It runs on your own computer. There is no cloud deployment.
- The login token is kept in the browser's local storage. That suits a demo, but a public product
  would usually use a secure cookie.

Built from a course specification, with Claude writing the code.

## Run it

You need Python 3.11 or newer and Node.js 22.12 or newer. Use two terminals, both opened in
this folder.

**Terminal 1: backend**

```bash
cd backend
python3 -m venv .venv             # Windows: python -m venv .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env              # Windows: copy .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Open `backend/.env`, replace `replace-me` with the line that the last command printed, and save.
Then start the API:

```bash
uvicorn app.main:app --reload
```

**Terminal 2: frontend**

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. The API's own test page is at <http://127.0.0.1:8000/docs>.

## Run the tests

In `backend`, with the virtual environment active:

```bash
pytest
```

## Where things live

```
backend/app/
  main.py      starts the API and creates the tables
  core/        settings, password hashing, login tokens
  db/          the database connection
  models/      the five tables, one file each
  schemas/     the JSON that goes in and out
  services/    the rules
  routers/     the API endpoints
backend/tests/ one file each for login, tables and applications
frontend/src/
  api/         the only code that calls the backend
  context/     who is logged in
  components/  shared pieces of screen: layout, forms, interview list
  pages/       one file per page: login, signup and the board
  styles/
```

The app creates tables that are missing, but it does not alter existing ones. If a table's columns
change during development, delete `backend/hiretrack.db` and restart. That erases local data.
