"""This site's public address, for links in emails and for limiting where protected videos play."""
import os
from fastapi import Request

SITE_URL = os.getenv("SITE_URL", "").strip().rstrip("/")

def site_url(request: Request | None = None) -> str:
    if SITE_URL: return SITE_URL
    return str(request.base_url).rstrip("/") if request is not None else ""

# ---------- details shown on the Privacy, Terms and Contact pages (set them on the server) ----------
from fastapi import APIRouter
router = APIRouter(prefix="/api")

OWNER = {k: os.getenv(v, "").strip() for k, v in (("name", "OWNER_NAME"), ("email", "CONTACT_EMAIL"), ("phone", "CONTACT_PHONE"),
                                                   ("address", "CONTACT_ADDRESS"), ("grievance", "GRIEVANCE_OFFICER"))}
POLICY_DATE = os.getenv("POLICY_DATE", "").strip()

@router.get("/site")
def site_info():
    from .consent import mail_ready
    return {**OWNER, "updated": POLICY_DATE, "mail": mail_ready()}
