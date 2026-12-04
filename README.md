# ConceptLab - Maharashtra SSC visual learning platform

Student web app (installable), student accounts with a sign-up form (name, email, password, school, class, board, language), editable profile, plans and purchase, per-student progress, an optional AI tutor, and an admin dashboard (overview, student database with search/edit/CSV export/password reset, content and uploads), in one FastAPI service.

## How it works
- **Students:** welcome screen > *Create account* (all details required) or *Sign in* (email + password) > dashboard. Nothing else is reachable without an account. The profile page edits the same record; changes are saved straight to the database. Passwords are stored as salted PBKDF2 hashes. Forgotten passwords are reset by the admin (Students > student > Reset password).
- **Admin:** `/admin.html`, password = `ADMIN_TOKEN`. Overview, Students, Content.
- **Content is per class.** On *Content*, pick Std 8, 9 or 10, then use the buttons to add, edit or delete subjects, chapters and topics, upload each topic's English/Marathi video and write its quiz. Students see only their own class's content: the subject list, lessons, quizzes and progress are filtered by the class in their profile, and video files are served only through short-lived signed links. The demo content is Std 10.
- **Database:** PostgreSQL when `DATABASE_URL` is set (Neon free tier works), otherwise `data/app.db` (SQLite) for local use. Tables are created on start; the main ones are `students`, `progress`, `activity`, `subs`, `orders` and the content tables.

## Run
    python -m venv venv && venv\Scripts\Activate.ps1      (Mac/Linux: source venv/bin/activate)
    pip install -r requirements.txt
    $env:ADMIN_TOKEN="pick-a-secret"; $env:SECRET_KEY="a-long-random-string"
    uvicorn app.main:app --port 8000
Open http://localhost:8000 (student) and /admin.html (admin). Std 10 demo content loads on first start (set SEED_DEMO=0 to skip).

## Install as an app (PWA)
The student site is an installable web app. On Android/desktop Chrome or Edge an "Install app" button appears; on iPhone/iPad Safari the page explains Share > Add to Home Screen. Installing needs HTTPS (Render provides it). Files: `web/manifest.json`, `web/sw.js` (service worker), `web/offline.html`, `web/icons/`. The service worker never caches `/api` or `/media`; when you change `sw.js`, bump `VERSION` so old caches are cleared.

## Settings (environment variables)
| Variable | Purpose |
|---|---|
| ADMIN_TOKEN, SECRET_KEY | Admin password and the key that signs login tokens. Always set both. If ADMIN_TOKEN is empty, a one-off password is printed in the server log; if SECRET_KEY is empty, a random key is used and everyone is signed out on each restart |
| DATABASE_URL | Postgres connection string (e.g. from Neon). Empty: local SQLite file in `data/` |
| RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET | Real payments. Without them purchase runs in demo mode (no money moves) |
| ANTHROPIC_API_KEY (+ TUTOR_MODEL) | Switches on the AI tutor |

## Before real students use it
Set DATABASE_URL, ADMIN_TOKEN and SECRET_KEY, set Razorpay keys, change the default prices in app/auth.py, add Razorpay webhooks, move lesson videos to permanent storage, and get parental-consent/privacy wording reviewed (students are minors; the app stores their name, email, school and class).

## Run with Docker
    cp .env.example .env      # then edit the values
    docker compose up -d --build
Data (SQLite database and uploaded media) lives in the `ssc-data` volume.

## Deploy
Every push to `main` runs `.github/workflows/ci.yml`: a smoke test, then a Docker image published to `ghcr.io/<owner>/<repo>:latest`.
GitHub Pages can't run this app (it needs a Python server), so run that image on any container host (a VPS with Docker, Render, Railway, Fly.io, Google Cloud Run…). Set the variables from `.env.example` there and give it a persistent disk mounted at `/data`, or the database resets on every restart.

### Render
`render.yaml` is a Render Blueprint. In the Render dashboard choose New > Blueprint, connect this GitHub repo, and fill in the variables it asks for (copy them from your local `.env`). Every push to `main` then redeploys.
It uses the **free plan**, whose disk is temporary. Student data therefore goes to a free **Neon** Postgres database: create a project at neon.com, copy its connection string, and set it as `DATABASE_URL` on Render. Uploaded lesson videos still live on the temporary disk and disappear on restart. The free service sleeps after ~15 minutes idle (first visit then takes about a minute).

## Test
    pip install -r requirements.txt httpx
    python tests/smoke_test.py                       # SQLite
    $env:DATABASE_URL="postgresql://..."; python tests/smoke_test.py   # Postgres
CI runs both (Postgres 16 service container).
