"""Email-OTP login, profile, plans/purchase, per-user progress, AI tutor."""
import os, re, json, time, hmac, hashlib, base64, secrets, smtplib, urllib.request
from datetime import date, timedelta
from email.message import EmailMessage
from fastapi import APIRouter, Header, HTTPException, Depends
from pydantic import BaseModel

router = APIRouter(prefix="/api")
SECRET = (os.getenv("SECRET_KEY", "").strip() or secrets.token_hex(32)).encode()   # unset: random per run (logins reset on restart)
SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
DEV = not SMTP_HOST                     # dev mode: OTP is printed and returned to the UI
RZP_ID, RZP_SECRET = os.getenv("RAZORPAY_KEY_ID"), os.getenv("RAZORPAY_KEY_SECRET")
PLANS = {"monthly": {"name_en": "Monthly", "name_mr": "मासिक", "price": 19900, "days": 30},
         "yearly": {"name_en": "Yearly", "name_mr": "वार्षिक", "price": 149900, "days": 365}}  # paise; placeholder prices
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def db():
    from .main import db as d
    return d()

def _sig(b: str) -> str:
    return hmac.new(SECRET, b.encode(), hashlib.sha256).hexdigest()

def make_token(uid: int) -> str:
    b = base64.urlsafe_b64encode(json.dumps({"uid": uid, "exp": time.time() + 30 * 86400}).encode()).decode().rstrip("=")
    return f"{b}.{_sig(b)}"

def user_opt(authorization: str = Header("")):
    try:
        b, sig = authorization.removeprefix("Bearer ").split(".")
        if not hmac.compare_digest(sig, _sig(b)): return None
        p = json.loads(base64.urlsafe_b64decode(b + "=="))
        if p["exp"] < time.time(): return None
        r = db().execute("select * from users where id=?", (p["uid"],)).fetchone()
        return dict(r) if r else None
    except Exception:
        return None

def user_req(u=Depends(user_opt)):
    if not u: raise HTTPException(401, "Please sign in")
    return u

def premium_until(uid: int) -> float:
    r = db().execute("select max(valid_until) v from subs where user=?", (uid,)).fetchone()
    return r["v"] or 0

def public_user(u):
    v = premium_until(u["id"])
    return {**{k: u[k] for k in ("id", "email", "name", "grade", "board", "lang")}, "premium": v > time.time(), "valid_until": v or None}

def send_mail(to: str, code: str):
    if DEV:
        print(f"[DEV] OTP for {to}: {code}"); return
    m = EmailMessage(); m["Subject"] = "Your sign-in code"; m["From"] = os.getenv("SMTP_FROM", os.getenv("SMTP_USER", "")); m["To"] = to
    m.set_content(f"Your sign-in code is {code}. It expires in 10 minutes. If you didn't ask for it, ignore this email.")
    with smtplib.SMTP(SMTP_HOST, int(os.getenv("SMTP_PORT", "587")), timeout=15) as s:   # fail fast if the host blocks SMTP
        s.starttls(); s.login(os.getenv("SMTP_USER", ""), os.getenv("SMTP_PASS", "")); s.send_message(m)

class EmailIn(BaseModel): email: str
class VerifyIn(BaseModel): email: str; code: str

@router.post("/auth/request-otp")
def request_otp(b: EmailIn):
    email = b.email.strip().lower()
    if not EMAIL.match(email): raise HTTPException(400, "Enter a valid email address")
    c = db(); r = c.execute("select sent from otps where email=?", (email,)).fetchone()
    if r and time.time() - r["sent"] < 45: raise HTTPException(429, "Please wait a few seconds before asking for another code")
    code = f"{secrets.randbelow(10**6):06d}"
    c.execute("insert or replace into otps(email,code_hash,expires,attempts,sent) values(?,?,?,0,?)", (email, _sig(email + code), time.time() + 600, time.time())); c.commit()
    try: send_mail(email, code)
    except Exception: raise HTTPException(502, "Couldn't send the email. Try again shortly.")
    return {"ok": True, "dev_code": code if DEV else None}

@router.post("/auth/verify-otp")
def verify_otp(b: VerifyIn):
    email = b.email.strip().lower(); c = db()
    r = c.execute("select * from otps where email=?", (email,)).fetchone()
    if not r or r["expires"] < time.time(): raise HTTPException(400, "This code has expired. Ask for a new one.")
    if r["attempts"] >= 5: raise HTTPException(429, "Too many wrong attempts. Ask for a new code.")
    if not hmac.compare_digest(r["code_hash"], _sig(email + b.code.strip())):
        c.execute("update otps set attempts=attempts+1 where email=?", (email,)); c.commit()
        raise HTTPException(400, "That code isn't right. Check the email and try again.")
    c.execute("delete from otps where email=?", (email,))
    c.execute("insert or ignore into users(email) values(?)", (email,)); c.commit()
    u = dict(c.execute("select * from users where email=?", (email,)).fetchone())
    return {"token": make_token(u["id"]), "user": public_user(u)}

class ProfileIn(BaseModel):
    name: str = ""; board: str = "Maharashtra SSC"; grade: str = "10"; lang: str = "en"

@router.get("/me")
def me(u=Depends(user_req)): return public_user(u)

@router.put("/me")
def update_me(b: ProfileIn, u=Depends(user_req)):
    if b.lang not in ("en", "mr"): raise HTTPException(400, "Unsupported language")
    c = db(); c.execute("update users set name=?,board=?,grade=?,lang=? where id=?", (b.name.strip()[:80], b.board[:40], b.grade[:4], b.lang, u["id"])); c.commit()
    return public_user(dict(c.execute("select * from users where id=?", (u["id"],)).fetchone()))

@router.get("/plans")
def plans(): return {"mode": "razorpay" if RZP_ID else "demo", "plans": PLANS}

class CheckoutIn(BaseModel): plan: str
class PayIn(BaseModel): order_id: str; payment_id: str = ""; signature: str = ""

@router.post("/checkout")
def checkout(b: CheckoutIn, u=Depends(user_req)):
    p = PLANS.get(b.plan)
    if not p: raise HTTPException(400, "Unknown plan")
    if RZP_ID:
        req = urllib.request.Request("https://api.razorpay.com/v1/orders", json.dumps({"amount": p["price"], "currency": "INR", "receipt": f"u{u['id']}-{int(time.time())}"}).encode(),
              {"Content-Type": "application/json", "Authorization": "Basic " + base64.b64encode(f"{RZP_ID}:{RZP_SECRET}".encode()).decode()})
        try: oid = json.load(urllib.request.urlopen(req, timeout=15))["id"]
        except Exception: raise HTTPException(502, "Payment provider is unavailable. Try again shortly.")
        mode = "razorpay"
    else:
        oid, mode = "demo_" + secrets.token_hex(8), "demo"
    c = db(); c.execute("insert into orders(id,user,plan,amount) values(?,?,?,?)", (oid, u["id"], b.plan, p["price"])); c.commit()
    return {"mode": mode, "order_id": oid, "amount": p["price"], "key": RZP_ID}

@router.post("/checkout/verify")
def verify_payment(b: PayIn, u=Depends(user_req)):
    c = db(); o = c.execute("select * from orders where id=? and user=?", (b.order_id, u["id"])).fetchone()
    if not o or o["status"] != "pending": raise HTTPException(400, "This order can't be confirmed")
    if RZP_ID:
        good = hmac.new(RZP_SECRET.encode(), f"{b.order_id}|{b.payment_id}".encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(good, b.signature): raise HTTPException(400, "Payment couldn't be verified")
    elif not b.order_id.startswith("demo_"): raise HTTPException(400, "Payment couldn't be verified")
    start = max(time.time(), premium_until(u["id"]))
    c.execute("update orders set status='paid' where id=?", (b.order_id,))
    c.execute("insert into subs(user,plan,valid_until) values(?,?,?)", (u["id"], o["plan"], start + PLANS[o["plan"]]["days"] * 86400)); c.commit()
    return public_user(dict(c.execute("select * from users where id=?", (u["id"],)).fetchone()))

@router.get("/topics/{tid}")
def topic(tid: int, u=Depends(user_opt)):
    c = db()
    t = c.execute("select t.*,ch.number cn,ch.subject_id sid from topics t join chapters ch on ch.id=t.chapter_id where t.id=?", (tid,)).fetchone()
    if not t: raise HTTPException(404, "Topic not found")
    first = c.execute("select min(number) m from chapters where subject_id=?", (t["sid"],)).fetchone()["m"]
    locked = t["cn"] != first and not (u and premium_until(u["id"]) > time.time())
    out = {"id": t["id"], "title_en": t["title_en"], "title_mr": t["title_mr"], "locked": locked}
    if not locked:
        out.update(questions=json.loads(t["questions"]), scenes=json.loads(t["scenes"] or "{}"),
                   lessons=[dict(r) for r in c.execute("select * from lessons where topic_id=? order by id", (tid,))])
    return out

class ProgIn(BaseModel):
    topic_id: int; watched: float | None = None; score: int | None = None

@router.post("/progress")
def save_progress(b: ProgIn, u=Depends(user_req)):
    c = db()
    c.execute("insert into user_progress(user,topic_id,watched,score) values(?,?,?,?) on conflict(user,topic_id) do update set watched=max(watched,coalesce(?,0)), score=coalesce(?,score)",
              (u["id"], b.topic_id, b.watched or 0, b.score, b.watched, b.score))
    c.execute("insert or ignore into activity values(?,?)", (u["id"], date.today().isoformat())); c.commit()
    return {"ok": True}

@router.get("/stats")
def stats(u=Depends(user_req)):
    c = db(); uid = u["id"]
    rows = c.execute("select s.id sid,s.name_en sn,s.name_mr sm,t.id tid,t.title_en,t.title_mr from topics t join chapters ch on ch.id=t.chapter_id join subjects s on s.id=ch.subject_id order by s.id,ch.number,t.ord").fetchall()
    pr = {r["topic_id"]: dict(r) for r in c.execute("select * from user_progress where user=?", (uid,))}
    done, revise, subj = [], [], {}
    for r in rows:
        p = pr.get(r["tid"], {}); d = (p.get("watched") or 0) >= .9
        s = subj.setdefault(r["sid"], {"id": r["sid"], "name_en": r["sn"], "name_mr": r["sm"], "done": 0, "total": 0}); s["total"] += 1
        item = {"id": r["tid"], "title_en": r["title_en"], "title_mr": r["title_mr"], "subject_en": r["sn"], "subject_mr": r["sm"], "score": p.get("score")}
        if d: s["done"] += 1; done.append(item)
        if p.get("score") is not None and p["score"] < 70: revise.append(item)
    days = {r["day"] for r in c.execute("select day from activity where user=?", (uid,))}
    d0 = date.today() if date.today().isoformat() in days else date.today() - timedelta(days=1); streak = 0
    while d0.isoformat() in days: streak += 1; d0 -= timedelta(days=1)
    return {"completed": len(done), "total": len(rows), "streak": streak, "revise": revise, "done": done, "subjects": list(subj.values())}

class TutorIn(BaseModel): topic_id: int; question: str
_calls: dict = {}

@router.post("/tutor")
def tutor(b: TutorIn, u=Depends(user_req)):
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key: return {"answer": None, "error": "The AI tutor isn't switched on yet."}
    k = (u["id"], date.today()); _calls[k] = _calls.get(k, 0) + 1
    if _calls[k] > 30: raise HTTPException(429, "Daily question limit reached. Try again tomorrow.")
    t = topic(b.topic_id, u)
    if t["locked"]: raise HTTPException(403, "Upgrade to unlock this topic")
    ctx = "\n".join(f"- {s.get('title_en','')}: {s.get('text_en','')}" for s in t["scenes"].get("scenes", []))
    system = (f"You are a friendly tutor for Maharashtra SSC Std X students. Topic: {t['title_en']}.\nLesson notes:\n{ctx}\n"
              "Answer only questions about this topic or its chapter, in simple steps. If off-topic, politely steer back. "
              f"Reply in {'Marathi' if u['lang']=='mr' else 'English'}. Keep it under 150 words. If unsure, say so.")
    body = {"model": os.getenv("TUTOR_MODEL", "claude-sonnet-5-5"), "max_tokens": 500, "system": system, "messages": [{"role": "user", "content": b.question[:500]}]}
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", json.dumps(body).encode(), {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    try: return {"answer": json.load(urllib.request.urlopen(req, timeout=40))["content"][0]["text"]}
    except Exception: return {"answer": None, "error": "The tutor couldn't answer right now. Try again."}
