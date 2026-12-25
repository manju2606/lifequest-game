# LifeQuest – The School of Life

Learn life. Play life. Master life.

LifeQuest is a safe, educational 3D adventure for children aged **5 to 15**. Children explore Central City, take quests, practise maths and life skills with Lumi, and earn badges. Parents create child profiles, give consent, set daily play time, and can see or delete everything the game stores.

> **Status: web app vertical slice built and tested.** Android is planned next, after the web slice is validated. See [docs/roadmap.md](docs/roadmap.md).

## What works now

| Area | Working |
|---|---|
| Parent accounts | Register with a recorded consent version, sign in, delete account (removes all child data) |
| Child profiles | Nickname (letters and spaces only), age 5–15, daily play limit, avatar with inclusive options |
| Play sessions | Parent starts a session for one child; the server enforces the daily time limit |
| Central City (3D) | Walk, run, jump, turn; keyboard and on-screen controls; interact with buildings, pickups and portals |
| Quest engine | Server-authoritative: visit, answer and collect stages; prerequisites; age filtering; hints |
| Learning mastery | Accuracy per skill (counting, addition, subtraction, multiplication, fractions), separate from rewards |
| Adventure progress | XP, stars and badges in their own ledger; purchases cannot touch mastery (no purchases exist) |
| Lumi | Curated hints and explanations from content; "I need help" points to a trusted adult; no free-text chat |
| Parent dashboard | Child progress, mastery, daily time, export as JSON, delete a profile |
| Content | One validated pack: 2 worlds, 9 locations, 6 quests, 6 badges |

Not yet built: Android build, Creator Studio, multiplayer, teacher portal, Kannada and Hindi translations, Admin Content Studio, parent-set quiet hours, moderation and reporting tools. These are listed in [docs/roadmap.md](docs/roadmap.md) and [docs/reports/vertical-slice-report.md](docs/reports/vertical-slice-report.md).

## Repository layout

```
apps/game-api/     FastAPI + SQLAlchemy + Alembic (Python 3.12)
apps/game-web/     React + TypeScript + Vite + Three.js (the child app and parent dashboard)
content/packs/     Versioned, validated content (worlds, locations, quests, badges)
infrastructure/    Dockerfiles and nginx
docs/              Architecture, API, child safety, content, decisions, roadmap, reports
```

## Run it locally (Windows PowerShell)

```powershell
cd apps\game-api
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:LQ_ENVIRONMENT = "local"
$env:LQ_SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(48))"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

In a second window:

```powershell
cd apps\game-web
npm ci
npm run dev        # http://localhost:5173
```

Open http://localhost:5173, choose **Parent sign in**, create an account, add a child and press **Play as …**.

## Tests

```powershell
cd apps\game-api
$env:LQ_ENVIRONMENT = "test"
.\.venv\Scripts\python.exe -m pytest -q          # 31 API and content tests
cd ..\game-web
npm run build                                    # typecheck and production build
```

To run the API tests against PostgreSQL: `$env:LQ_TEST_DATABASE_URL = "postgresql+psycopg://user:pass@127.0.0.1:15433/lq_test"`.

## Docker Compose

```powershell
copy .env.example .env      # then set LQ_SECRET_KEY and POSTGRES_PASSWORD
docker compose up -d --build
```

Web: http://127.0.0.1:18281 · API: http://127.0.0.1:8201/api/v1/health. Host ports are set in `.env`.

## Child safety at a glance

- No chat between players, no public profiles, no messages from strangers.
- Children never create accounts or type personal data. Parents set nicknames.
- Consent is recorded with a version. Changing the consent text requires a new version.
- Daily play time is enforced by the server, not only by the browser.
- No advertising, purchases, loot boxes or gambling mechanics.
- Lumi uses only curated content. Requests for help go to a trusted adult.

Full policy: [docs/safety/child-safety.md](docs/safety/child-safety.md). **The legal review for children's data (India's DPDP Act 2023 and other markets) has not been done and is required before real children use the service.**

## Documentation

- [Architecture](docs/architecture/overview.md)
- [API reference](docs/api/README.md)
- [Child safety and privacy](docs/safety/child-safety.md)
- [Content authoring](docs/content/authoring.md)
- [Decisions](docs/decisions/decisions.md)
- [Roadmap and Android plan](docs/roadmap.md)
- [Vertical slice report](docs/reports/vertical-slice-report.md)
- [Audit of the earlier LifeQuest specification](docs/audit-reference.md)
