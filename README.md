# ConceptLab - Maharashtra SSC visual learning platform

Student app (web), email-OTP login, profile, plans and purchase, admin upload, per-user progress and an optional AI tutor, in one FastAPI service.

## Run
    python -m venv venv && venv\Scripts\Activate.ps1      (Mac/Linux: source venv/bin/activate)
    pip install -r requirements.txt
    $env:ADMIN_TOKEN="pick-a-secret"; $env:SECRET_KEY="a-long-random-string"
    uvicorn app.main:app --port 8000
Open http://localhost:8000 (student) and /admin.html (content). Demo content loads on first start (set SEED_DEMO=0 to skip).

## Install as an app (PWA)
The student site is an installable web app. On Android/desktop Chrome or Edge an "Install app" button appears; on iPhone/iPad Safari the page explains Share > Add to Home Screen. Installing needs HTTPS (Render provides it). Files: `web/manifest.json`, `web/sw.js` (service worker), `web/offline.html`, `web/icons/`. The service worker never caches `/api` or `/media`; when you change `sw.js`, bump `VERSION` so old caches are cleared.

## Settings (environment variables)
| Variable | Purpose |
|---|---|
| ADMIN_TOKEN, SECRET_KEY | Admin password and the key that signs login tokens. Always set both. If ADMIN_TOKEN is empty, a one-off password is printed in the server log; if SECRET_KEY is empty, a random key is used and everyone is signed out on each restart |
| SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, SMTP_FROM | Sends the OTP email. Without SMTP_HOST the app is in dev mode: the code is printed in the server window and shown on the login screen |
| RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET | Real payments. Without them purchase runs in demo mode (no money moves) |
| ANTHROPIC_API_KEY (+ TUTOR_MODEL) | Switches on the AI tutor |

## Before real students use it
Turn off dev mode (set SMTP), set Razorpay keys, serve over HTTPS, change the default prices in app/auth.py, add Razorpay webhooks, and get parental-consent/privacy wording reviewed.

## Run with Docker
    cp .env.example .env      # then edit the values
    docker compose up -d --build
Data (SQLite database and uploaded media) lives in the `ssc-data` volume.

## Deploy
Every push to `main` runs `.github/workflows/ci.yml`: a smoke test, then a Docker image published to `ghcr.io/<owner>/<repo>:latest`.
GitHub Pages can't run this app (it needs a Python server), so run that image on any container host (a VPS with Docker, Render, Railway, Fly.io, Google Cloud Run…). Set the variables from `.env.example` there and give it a persistent disk mounted at `/data`, or the database resets on every restart.

### Render
`render.yaml` is a Render Blueprint. In the Render dashboard choose New > Blueprint, connect this GitHub repo, and fill in the variables it asks for (copy them from your local `.env`). Every push to `main` then redeploys.
It uses the **free plan**, which has two limits: no persistent disk (accounts, progress and uploads reset on every restart or redeploy) and blocked outbound SMTP (leave `SMTP_HOST` empty, so the sign-in code is shown on screen and anyone can sign in as any email). Use it for testing only. For real students change `plan` to `starter`, uncomment the `disk` block and set the `SMTP_*` values.

## Test
    pip install -r requirements.txt httpx
    python tests/smoke_test.py
