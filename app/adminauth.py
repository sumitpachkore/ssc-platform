"""Admin password check (the ADMIN_TOKEN header), shared by every admin route.
Wrong passwords are counted per visitor address, so someone guessing can't lock the real admin out."""
import os, secrets
from fastapi import Header, HTTPException, Request
from . import limits

TOKEN = os.getenv("ADMIN_TOKEN", "").strip()
if not TOKEN:  # never fall back to a guessable default: make a one-off password and print it
    TOKEN = secrets.token_urlsafe(16)
    print(f"[WARN] ADMIN_TOKEN is not set. Admin password for this run: {TOKEN}")

def admin(request: Request, x_admin_token: str = Header("")):
    ip = limits.client_ip(request)
    limits.check("admin", ip, 10, 900, "Too many wrong admin passwords. Wait 15 minutes.")
    if not secrets.compare_digest(x_admin_token.encode(), TOKEN.encode()):
        if x_admin_token: limits.count("admin", ip)   # a missing password is not a guess
        raise HTTPException(401, "Wrong admin password")
