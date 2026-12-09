"""Admin password check (the ADMIN_TOKEN header), shared by every admin route."""
import os, time, secrets
from fastapi import Header, HTTPException

TOKEN = os.getenv("ADMIN_TOKEN", "").strip()
if not TOKEN:  # never fall back to a guessable default: make a one-off password and print it
    TOKEN = secrets.token_urlsafe(16)
    print(f"[WARN] ADMIN_TOKEN is not set. Admin password for this run: {TOKEN}")
_fails: list = []

def admin(x_admin_token: str = Header("")):
    t = time.time(); _fails[:] = [x for x in _fails if t - x < 900]
    if len(_fails) >= 20: raise HTTPException(429, "Too many wrong admin passwords. Wait 15 minutes.")
    if not secrets.compare_digest(x_admin_token.encode(), TOKEN.encode()):
        _fails.append(t); raise HTTPException(401, "Wrong admin password")
