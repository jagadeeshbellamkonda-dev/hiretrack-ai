# HireTrack AI

A web app that helps job seekers see how well their resume fits a job, and track every
application from wishlist to offer.

**Status: complete.** All 4 steps are done.

- [x] Project setup, database, signup, login and logout
- [x] Application pipeline on a Kanban board, with interview dates
- [x] AI Resume Match: fit score, missing skills and three tailored bullet points
- [x] Job-hunt dashboard and demo data

## Screenshots

### Application board
![Application board with five stages](docs/screenshots/board.png)

### AI resume match
![Match score, missing skills and tailored bullets](docs/screenshots/match.png)

### Dashboard
![Response rate, applications by stage and this week's interviews](docs/screenshots/dashboard.png)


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
  S -->|"one function"| AI["AI client: app/ai"]
  AI --> F["Fake: sample data"]
  AI --> O["Ollama on your computer"]
  AI --> C["Claude API"]
```

| Layer | Technology |
| --- | --- |
| Frontend | React, Vite, React Query |
| Backend | FastAPI, SQLAlchemy |
| Database | SQLite |
| Login | JWT and bcrypt |
| AI | Fake, Ollama or Claude |
| PDF text | pypdf |

## Design decisions

- **Routers hold no rules.** They check the request and call a service, so the rules can be tested
  and changed in one place.
- **The backend protects the data.** Private endpoints check the login token themselves and never
  rely on the frontend to hide a page.
- **AI sits behind one client.** Only `app/ai` knows which provider is used, tests never call a real
  model, and the API key never reaches the browser.
- **The model never gives a score.** It lists skills with a quote from your resume. Python checks
  each quote and does the maths: required skills count twice as much as the others.

## How the response rate is worked out

**Response rate = replies ÷ sent**, as a whole percent with halves rounded up (62.5% shows as 63%).
If nothing has been sent, the dashboard says so instead of showing 0%.

- **Sent:** applications in Applied, Interview or Offer. A Rejected one counts only if it has an
  applied date or at least one interview. Wishlist never counts.
- **Reply:** a sent application that is in Interview, Offer or Rejected, or has at least one
  interview. Each application counts once.

"This week" is Monday 00:00 to the next Monday 00:00 in your local time.

## What it will not do

It does not apply to jobs for you, scrape job boards, or read your email or calendar.

## Known limits

- It runs on your own computer. There is no cloud deployment.
- The login token is kept in the browser's local storage. That suits a demo, but a public product
  would usually use a secure cookie.
- **Privacy.** With `claude`, your resume and the job description are sent to Anthropic, and the
  default model requires 30-day data retention. `fake` sends nothing, and `ollama` sends the text
  only to `OLLAMA_HOST`.
- A resume and a job description can each be 15,000 characters. With `ollama`, both together can
  be 18,000, because a longer text might not fit and Ollama would drop part of it without saying.
  Text that uses many tokens per character, such as some non-English scripts, could still overflow.
- A quote only has to appear somewhere in the resume. It does not prove the quote shows the skill.
- Number warnings see digits only, not words such as "thirty". Always check every bullet.
- The provider name is not saved, and a match result leaves the screen when you reload.
- If you delete an application, its match can be saved again.
- Scanned PDFs have no text to read. Paste the text instead.
- A Rejected application that was sent counts as a reply, even if you marked it rejected after
  hearing nothing. That can make the response rate look better than it is.
- The app keeps no history of stages. If you move an application back to Applied and it has no
  interview, its reply is no longer counted.
- The response rate covers all your applications, not a chosen period.
- **The demo password is public** (it is in this code). The demo user is for local use only.
  Anyone who signs up as `demo@example.com` would have that account replaced by `--reset`.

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

## Load the demo data

In `backend`, with the virtual environment active:

```bash
python -m app.demo
```

It creates `demo@example.com` with the password `demo-password-123`, a made-up resume and 10
invented applications with interviews, dated around today. It calls no AI and creates no match, so
you can run one yourself.

If the demo user already exists, nothing changes. `python -m app.demo --reset` replaces that user's
data, including its matches, and leaves every other user alone. Because the password is public, use
the demo user on your own computer only.

## Choose an AI provider

Set `AI_PROVIDER` in `backend/.env`, then stop and start the backend. Leave `AI_MODEL` empty to use
the provider's default, and empty it again when you switch provider.

| `AI_PROVIDER` | What you need | Default model |
| --- | --- | --- |
| `fake` (default) | Nothing. The results are sample data. | none |
| `ollama` | [Ollama](https://ollama.com) running, then `ollama pull qwen2.5:7b` | `qwen2.5:7b` |
| `claude` | `ANTHROPIC_API_KEY` in `backend/.env`. Calls cost money. | `claude-opus-5-6` |

## Run the tests

In `backend`, with the virtual environment active:

```bash
pytest
```

## Where things live

```
backend/app/
  main.py      starts the API and creates the tables
  demo.py      loads the demo data
  core/        settings, password hashing, login tokens
  db/          the database connection
  models/      the five tables, one file each
  schemas/     the JSON that goes in and out
  ai/          the only code that knows about AI providers
  services/    the rules
  routers/     the API endpoints
backend/tests/ one file for each feature
frontend/src/
  api/         the only code that calls the backend
  context/     who is logged in
  components/  shared pieces of screen: layout, forms, interviews, match result
  pages/       one file per page: login, signup, board, Resume Match and dashboard
  styles/
```

The app creates tables that are missing, but it does not alter existing ones. If a table's columns
change during development, delete `backend/hiretrack.db` and restart. That erases local data.
