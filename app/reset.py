"""Forgot password: a one-hour link by email (needs the email service, see consent.py). Without email set up,
students ask the admin, who makes a temporary password (Admin > Students)."""
import time, hashlib, secrets, threading
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from .db import db
from .auth import make_token, public, hash_password, check_new_password
from . import consent
from .consent import mail_ready, _esc
from .site import site_url
from . import limits

router = APIRouter(prefix="/api")
LINK_MINUTES = 60
_h = lambda t: hashlib.sha256(t.encode()).hexdigest()

class ForgotIn(BaseModel): email: str

@router.post("/auth/forgot")
def forgot(b: ForgotIn, request: Request):
    """The same answer whether or not an account uses the email, so nobody can test which emails have accounts."""
    if not mail_ready(): return {"ok": True, "mail": False}
    email, ip = b.email.strip().lower()[:254], limits.client_ip(request)
    limits.check("forgot", ip, 10, 3600, "Too many requests from this network. Try again in an hour.")
    limits.check("forgot", email, 3, 3600, "We've already sent a few links. Check your inbox and spam folder, or try again in an hour.")
    limits.count("forgot", ip); limits.count("forgot", email)
    with db() as c:
        s = c.one("select id, name, email, lang from students where email=? and coalesce(disabled,0)=0", (email,))
        if s:
            token = secrets.token_urlsafe(24)
            c.run("delete from password_resets where student_id=?", (s["id"],))
            c.run("insert into password_resets(token, student_id, exp) values(?,?,?)", (_h(token), s["id"], time.time() + LINK_MINUTES * 60))
    if s:
        link = f"{site_url(request)}/#/reset/{token}"
        html = (f"<p>Hi {_esc(s['name'])},</p><p>Someone asked to reset your ConceptLab password. Tap the button to choose a new one. "
                f"The link works for {LINK_MINUTES} minutes.</p><p><a href=\"{link}\" style=\"background:#5b3fd9;color:#fff;padding:12px 18px;"
                f"border-radius:10px;text-decoration:none;display:inline-block\">Choose a new password</a></p>"
                f"<p>If you didn't ask for this, ignore this email; your password stays the same.</p><hr>"
                f"<p>नमस्कार {_esc(s['name'])}, तुमचा ConceptLab पासवर्ड बदलण्यासाठी वरील बटणावर टॅप करा. ही लिंक {LINK_MINUTES} मिनिटे चालेल. "
                f"तुम्ही ही विनंती केली नसेल तर हा ईमेल दुर्लक्षित करा.</p>")
        text = (f"Hi {s['name']},\n\nChoose a new ConceptLab password here (works for {LINK_MINUTES} minutes):\n{link}\n\n"
                f"If you didn't ask for this, ignore this email.")
        def go():
            try: consent.send_mail(s["email"], "Reset your ConceptLab password", html, text)
            except Exception as e: print("[reset mail]", e)
        threading.Thread(target=go, daemon=True).start()   # in the background: the answer takes as long either way
    return {"ok": True, "mail": True}

class ResetIn(BaseModel): token: str; password: str

@router.post("/auth/reset")
def reset(b: ResetIn):
    with db() as c:
        r = c.one("select student_id, exp from password_resets where token=?", (_h(b.token or ""),))
        if not r or r["exp"] < time.time():
            raise HTTPException(400, "This link has expired or was already used. Ask for a new one.")
        check_new_password(b.password)
        c.run("update students set pw_hash=?, token_version=token_version+1 where id=?", (hash_password(b.password), r["student_id"]))
        c.run("delete from password_resets where student_id=? or exp < ?", (r["student_id"], time.time()))
        s = c.one("select * from students where id=?", (r["student_id"],))
        if s["disabled"]: raise HTTPException(403, "This account is disabled. Contact your teacher or the admin.")
        return {"token": make_token(s), "user": public(c, s)}   # signed in on this device; every other device signed out
