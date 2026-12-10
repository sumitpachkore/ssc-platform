# ConceptLab - Maharashtra SSC visual learning platform

Student web app (installable), student accounts with a sign-up form (name, email, password, school, class, board, language), editable profile, plans and purchase, per-student progress, an optional AI tutor, and an admin dashboard (overview, student database with search/edit/CSV export/password reset, content and uploads), in one FastAPI service.

## How it works
- **Students:** welcome screen > *Create account* (all details required) or *Sign in* (email + password) > dashboard. Nothing else is reachable without an account. The profile page edits the same record; changes are saved straight to the database. Passwords are stored as salted PBKDF2 hashes. Forgot password sends a one-hour link by email (when Brevo is set up); otherwise the admin resets it (Students > student > Reset password).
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
The student site is an installable web app. On Android/desktop Chrome or Edge an "Install app" button appears; on iPhone/iPad Safari the page explains Share > Add to Home Screen. Installing needs HTTPS (Caddy in docker-compose gets a free certificate; most hosts provide it). Files: `web/manifest.json`, `web/sw.js` (service worker), `web/offline.html`, `web/icons/`. The service worker never caches `/api` or `/media`; when you change `sw.js`, bump `VERSION` so old caches are cleared.

## Settings (environment variables)
| Variable | Purpose |
|---|---|
| ADMIN_TOKEN, SECRET_KEY | Admin password and the key that signs login tokens. Always set both. If ADMIN_TOKEN is empty, a one-off password is printed in the server log; if SECRET_KEY is empty, a random key is used and everyone is signed out on each restart |
| DATABASE_URL | Postgres connection string (e.g. from Neon). Empty: local SQLite file in `data/` |
| RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET | Real payments. Without them purchase runs in demo mode (no money moves) |
| ANTHROPIC_API_KEY (+ TUTOR_MODEL) | Switches on the AI tutor |
| SITE_URL | The site's public address (email links, where protected videos may play) |
| S3_ENDPOINT, S3_BUCKET, S3_ACCESS_KEY_ID, S3_SECRET_ACCESS_KEY, S3_REGION | Permanent file storage (Cloudflare R2 or any S3-compatible bucket) |
| BREVO_API_KEY, MAIL_FROM | Emails: parent consent links and forgot-password links |
| OWNER_NAME, CONTACT_EMAIL, CONTACT_PHONE, CONTACT_ADDRESS, GRIEVANCE_OFFICER, POLICY_DATE | Shown on /legal.html |
| VDOCIPHER_API_SECRET | Protected (DRM) lesson videos |
| CLIENT_IP_HEADER | Only behind Cloudflare's proxy: `cf-connecting-ip` |

## Before real students use it
Set DATABASE_URL, ADMIN_TOKEN and SECRET_KEY, set Razorpay keys, change the default prices in app/auth.py, add Razorpay webhooks, move lesson videos to permanent storage, and get parental-consent/privacy wording reviewed (students are minors; the app stores their name, email, school and class).

## Run with Docker (any computer or server)
    cp .env.example .env      # then fill in the values
    docker compose up -d --build                      # http://localhost:8000
On a server with a domain: set `DOMAIN` and `SITE_URL` in `.env`, point the domain's DNS at the server, then
    docker compose --profile https up -d --build      # https://your-domain, certificate by Caddy (Caddyfile)
Uploaded files live in the `ssc-data` volume, and are copied to cloud storage when the `S3_` settings are filled in.

## Deploy
Every push to `main` runs `.github/workflows/ci.yml`: the smoke test (SQLite and Postgres), then a Docker image published to `ghcr.io/<owner>/<repo>:latest`.
The app is one Docker container and runs on any host. Free options:
- **Oracle Cloud Always Free** (an always-on Arm VM): install Docker, clone the repo, use the `https` profile above.
- **Google Cloud Run** (free monthly allowance, sleeps when idle): deploy the image; it sets `$PORT`.
- **Koyeb, Railway, Fly.io**: deploy the image or the repo's Dockerfile.

Whatever the host:
- `DATABASE_URL`: a Postgres database (Neon free plan) so student records survive any server change.
- `S3_*`: an S3-compatible bucket (Cloudflare R2: 10 GB free, no download fees) so uploaded voices, subtitles, notes, papers, photos and unprotected videos survive too. Files uploaded before it was set are copied on the next start.
- `SITE_URL`: the site's address.
- On hosts that sleep when idle, add the `ADMIN_TOKEN` secret and `SITE_URL` variable to the GitHub repo so `.github/workflows/reminders.yml` wakes the app hourly for reminders.
- Fill in the contact settings for `/legal.html` (privacy policy, terms, refunds, contact, grievance officer).

## Test
    pip install -r requirements.txt httpx
    python tests/smoke_test.py                       # SQLite
    $env:DATABASE_URL="postgresql://..."; python tests/smoke_test.py   # Postgres
CI runs both (Postgres 16 service container).
