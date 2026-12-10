"""Parental consent and deleting an account.

India's data protection law (DPDP Act 2023 and its 2025 rules) asks for a parent's consent before a child's data is
used. Every student needs it (school students are under 18); verified teachers don't.

How a parent agrees:
  - by email, once an email service is set up (BREVO_API_KEY and MAIL_FROM on the server): the parent gets a link
    and approves on their own phone, which is the stronger proof;
  - until then, on the student's screen: the parent enters their name, relation and phone and agrees.
Every consent is recorded (who, how, when, from which address). Until a parent agrees the student only sees the
consent screen. Withdrawing consent = deleting the account, which erases the student's data.
"""
import os, re, json, time, hashlib, secrets, urllib.request
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from .db import db, now
from .auth import student_any, public, check_password, consent_ok
from .adminauth import admin
from . import limits
from .site import site_url

router = APIRouter(prefix="/api")
admin_router = APIRouter(prefix="/api/admin", dependencies=[Depends(admin)])

MAIL_KEY, MAIL_FROM = os.getenv("BREVO_API_KEY", "").strip(), os.getenv("MAIL_FROM", "").strip()
LINK_MINUTES = 5   # short on purpose; the student can send a new link
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)
RELATIONS = ("mother", "father", "guardian")

def mail_ready() -> bool: return bool(MAIL_KEY and MAIL_FROM)

def send_mail(to: str, subject: str, html: str, text: str):
    """Send one email through Brevo's web API (works on every host, including ones that block ordinary SMTP)."""
    body = {"sender": {"name": "ConceptLab", "email": MAIL_FROM}, "to": [{"email": to}], "subject": subject,
            "htmlContent": html, "textContent": text}
    req = urllib.request.Request("https://api.brevo.com/v3/smtp/email", data=json.dumps(body).encode(), method="POST",
                                 headers={"api-key": MAIL_KEY, "content-type": "application/json", "accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        if r.status >= 300: raise RuntimeError(f"mail service answered {r.status}")

def _mask(email: str) -> str:
    name, _, dom = email.partition("@"); return (name[:2] + "***@" + dom) if dom else ""

def _hash(t: str) -> str: return hashlib.sha256(t.encode()).hexdigest()

def _record(c, sid: int, parent: str, relation: str, contact: str, method: str, ip: str, token: str | None = None,
            approved: bool = False) -> int:
    return c.val("insert into consents(student_id, parent_name, relation, contact, method, token, ip, created, approved) "
                 "values(?,?,?,?,?,?,?,?,?) returning id",
                 (sid, parent, relation, contact, method, token, ip, now(), now() if approved else None))

def _approve(c, sid: int, cid: int):
    c.run("update consents set approved=? where id=?", (now(), cid))
    c.run("update students set consent_at=? where id=? and consent_at is null", (now(), sid))

def _parent(name: str, relation: str) -> tuple:
    name = " ".join((name or "").split())[:80]
    if len(name) < 2: raise HTTPException(400, "Enter the parent's full name")
    if relation not in RELATIONS: raise HTTPException(400, "Choose mother, father or guardian")
    return name, relation

@router.get("/consent")
def consent_status(s=Depends(student_any)):
    with db() as c:
        p = c.one("select contact, created from consents where student_id=? and method='email' and approved is null "
                  "order by id desc limit 1", (s["id"],))
    return {"done": consent_ok(s), "mode": "email" if mail_ready() else "screen",
            "pending": {"to": _mask(p["contact"]), "sent": p["created"]} if p and p["created"] > time.time() - LINK_MINUTES * 60 else None}

class ScreenIn(BaseModel): parent_name: str; relation: str; phone: str; agree: bool

@router.post("/consent/screen")
def consent_on_screen(b: ScreenIn, request: Request, s=Depends(student_any)):
    if mail_ready(): raise HTTPException(400, "Your parent approves by email. Enter their email address.")
    name, rel = _parent(b.parent_name, b.relation)
    phone = re.sub(r"\D", "", b.phone)[-10:]
    if not re.fullmatch(r"[6-9]\d{9}", phone): raise HTTPException(400, "Enter the parent's 10-digit mobile number")
    if not b.agree: raise HTTPException(400, "The parent needs to tick the box to agree")
    with db() as c:
        cid = _record(c, s["id"], name, rel, phone, "screen", limits.client_ip(request))
        _approve(c, s["id"], cid)
        return public(c, c.one("select * from students where id=?", (s["id"],)))

class EmailIn(BaseModel): parent_name: str; relation: str; email: str

@router.post("/consent/email")
def consent_by_email(b: EmailIn, request: Request, s=Depends(student_any)):
    if not mail_ready(): raise HTTPException(400, "Email isn't set up yet. Your parent can agree on this screen.")
    name, rel = _parent(b.parent_name, b.relation)
    to = b.email.strip().lower()
    if not EMAIL.match(to) or len(to) > 254: raise HTTPException(400, "Enter a valid email address")
    if to == s["email"].lower(): raise HTTPException(400, "Enter your parent's email, not your own")
    ip = limits.client_ip(request)
    limits.check("consent-mail", f"s{s['id']}", 10, 86400, "You've sent 10 emails today. Ask your parent to check their inbox and spam folder.")
    limits.check("consent-mail", ip, 30, 3600, "Too many emails from this network. Try again in an hour.")
    token = secrets.token_urlsafe(24); link = f"{site_url(request)}/parent.html#{token}"
    child = s["name"]
    html = (f"<p>Namaste {_esc(name)},</p><p><b>{_esc(child)}</b> (Std {_esc(s['grade'])}, {_esc(s['school'])}) has signed up for "
            f"ConceptLab, a learning app for Maharashtra SSC students. The law needs your consent before your child can use it.</p>"
            f"<p><a href=\"{link}\" style=\"background:#6d4aff;color:#fff;padding:12px 18px;border-radius:10px;text-decoration:none;display:inline-block\">"
            f"Read and approve</a></p><p>The link works for {LINK_MINUTES} minutes only. If you don't know this child, ignore this email.</p>"
            f"<hr><p>नमस्कार {_esc(name)},</p><p><b>{_esc(child)}</b> यांनी ConceptLab वर खाते उघडले आहे. कायद्यानुसार तुमची संमती आवश्यक आहे. "
            f"वरील बटणावर टॅप करून माहिती वाचा आणि मान्यता द्या. ही लिंक फक्त {LINK_MINUTES} मिनिटे चालेल.</p>")
    text = (f"Namaste {name},\n\n{child} (Std {s['grade']}, {s['school']}) has signed up for ConceptLab. The law needs your "
            f"consent before your child can use it. Read and approve here (works for {LINK_MINUTES} minutes only):\n{link}\n\n"
            f"If you don't know this child, ignore this email.")
    try: send_mail(to, f"Please approve {child}'s ConceptLab account", html, text)
    except Exception as e:
        print("[consent mail]", e); raise HTTPException(502, "The email couldn't be sent. Try again in a few minutes.")
    limits.count("consent-mail", f"s{s['id']}"); limits.count("consent-mail", ip)
    with db() as c: _record(c, s["id"], name, rel, to, "email", ip, _hash(token))
    return {"ok": True, "to": _mask(to)}

def _esc(x) -> str:
    return str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

def _link(c, token: str):
    r = c.one("select k.*, s.name child, s.school, s.grade from consents k join students s on s.id=k.student_id "
              "where k.token=? and k.method='email'", (_hash(token or ""),))
    if not r or r["created"] < time.time() - LINK_MINUTES * 60:
        raise HTTPException(404, "This link has expired. Ask your child to send a new one from the app.")
    return r

class LinkIn(BaseModel): t: str

@router.post("/consent/link/info")
def link_info(b: LinkIn):
    with db() as c: r = _link(c, b.t)
    return {"child": r["child"], "school": r["school"], "grade": r["grade"], "parent": r["parent_name"], "approved": bool(r["approved"])}

@router.post("/consent/link/approve")
def link_approve(b: LinkIn, request: Request):
    with db() as c:
        r = _link(c, b.t)
        if not r["approved"]:
            c.run("update consents set ip=? where id=?", (limits.client_ip(request), r["id"]))
            _approve(c, r["student_id"], r["id"])
    return {"ok": True}

# ---------- deleting an account (also how consent is withdrawn) ----------
def delete_student(c, sid: int):
    """Erase a student and everything they made. Payment records stay for tax law, without the student."""
    from .community import drop_photos
    names = {r["name"] for r in c.all("select name from photos where student_id=?", (sid,))}
    names |= {r["photo"] for r in c.all("select photo from doubts where student_id=? and photo is not null", (sid,))}
    names |= {r["photo"] for r in c.all("select photo from answers where student_id=? and photo is not null", (sid,))}
    names |= {r["photo"] for r in c.all("select a.photo from answers a join doubts d on d.id=a.doubt_id "
                                        "where d.student_id=? and a.photo is not null", (sid,))}
    drop_photos(c, names)
    c.run("update orders set student_id=null where student_id=?", (sid,))
    c.run("update students set referred_by=null where referred_by=?", (sid,))
    c.run("update doubts set best_answer=null where best_answer in (select id from answers where student_id=?)", (sid,))
    c.run("delete from note_once where student_id=?", (sid,))
    c.run("delete from students where id=?", (sid,))   # everything else goes with it (on delete cascade)

class DeleteIn(BaseModel): password: str

@router.post("/me/delete")
def delete_me(b: DeleteIn, request: Request, s=Depends(student_any)):
    ip = limits.client_ip(request)
    limits.check("delete", ip, 10, 900, "Too many attempts. Wait 15 minutes.")
    if not check_password(b.password, s["pw_hash"]):
        limits.count("delete", ip); raise HTTPException(400, "Your password is incorrect")
    with db() as c: delete_student(c, s["id"])
    return {"ok": True}

@admin_router.delete("/students/{sid}")
def admin_delete_student(sid: int):
    """For a parent who asks by phone or in person."""
    with db() as c:
        if not c.one("select 1 x from students where id=?", (sid,)): raise HTTPException(404, "Student not found")
        delete_student(c, sid)
    return {"ok": True}

class AdminConsentIn(BaseModel): parent_name: str; relation: str; note: str = ""

@admin_router.post("/students/{sid}/consent")
def admin_consent(sid: int, b: AdminConsentIn):
    """The parent agreed in person or on a signed paper form (e.g. collected by the school)."""
    name, rel = _parent(b.parent_name, b.relation)
    with db() as c:
        if not c.one("select 1 x from students where id=?", (sid,)): raise HTTPException(404, "Student not found")
        cid = _record(c, sid, name, rel, " ".join(b.note.split())[:200], "admin", "admin")
        _approve(c, sid, cid)
    return {"ok": True}
