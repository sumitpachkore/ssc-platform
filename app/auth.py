"""Student accounts (sign-up with profile, password sign-in), profile, plans/purchase,
per-student progress and the optional AI tutor."""
import os, re, json, time, hmac, hashlib, base64, secrets, urllib.request
from datetime import date, timedelta
from fastapi import APIRouter, Header, HTTPException, Depends, Request
from . import limits
from pydantic import BaseModel
from .db import db, now

router = APIRouter(prefix="/api")
SECRET = (os.getenv("SECRET_KEY", "").strip() or secrets.token_hex(32)).encode()   # unset: random per run (sign-ins reset on restart)
RZP_ID, RZP_SECRET = os.getenv("RAZORPAY_KEY_ID"), os.getenv("RAZORPAY_KEY_SECRET")
# Without Razorpay keys, buying is switched off. PAYMENTS_DEMO=1 (for local testing only) grants membership without paying.
DEMO_PAY = not RZP_ID and os.getenv("PAYMENTS_DEMO") == "1"
PLANS = {"monthly": {"name_en": "Monthly", "name_mr": "मासिक", "price": 19900, "days": 30},
         "yearly": {"name_en": "Yearly", "name_mr": "वार्षिक", "price": 149900, "days": 365}}  # paise; placeholder prices
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
GRADES = ("8", "9", "10")
BOARDS = ("Maharashtra SSC",)
TOKEN_DAYS = 30

# ---------- passwords and sign-in tokens ----------
def hash_password(pw: str) -> str:
    salt = secrets.token_bytes(16); n = 240_000
    return f"pbkdf2_sha256${n}${salt.hex()}${hashlib.pbkdf2_hmac('sha256', pw.encode(), salt, n).hex()}"

def check_password(pw: str, stored: str) -> bool:
    try:
        _, n, salt, h = stored.split("$")
        return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), int(n)).hex(), h)
    except Exception:
        return False

def _sig(b: str) -> str:
    return hmac.new(SECRET, b.encode(), hashlib.sha256).hexdigest()

def make_token(s: dict) -> str:
    b = base64.urlsafe_b64encode(json.dumps({"sid": s["id"], "v": s["token_version"], "exp": time.time() + TOKEN_DAYS * 86400,
                                             "j": secrets.token_hex(8)}).encode()).decode().rstrip("=")
    return f"{b}.{_sig(b)}"

# Lesson files are served only through short-lived signed links, handed out with the topic
# to students of that topic's class (and to the admin).
MEDIA_HOURS = 6

def media_url(name: str | None) -> str | None:
    if not name: return None
    exp = int(time.time()) + MEDIA_HOURS * 3600
    return f"/media/{name}?e={exp}&s={_sig(f'media:{name}:{exp}')[:32]}"

def media_ok(name: str, e: int, sig: str) -> bool:
    return e >= time.time() and hmac.compare_digest(sig, _sig(f"media:{name}:{e}")[:32])

def signed_lessons(rows: list) -> list:
    # a protected video (DRM, see drm.py) is played through a pass from /api/lessons/{id}/play, not a file link
    vurl = lambda r: f"vdo:{r['id']}" if (r.get("video") or "").startswith("vdo:") else media_url(r.get("video"))
    return [{**r, "video_url": vurl(r), "subs_url": media_url(r.get("subs")), "note_url": media_url(r.get("note")), "audio_url": media_url(r.get("audio"))} for r in rows]

def token_payload(authorization: str) -> dict | None:
    """The signed contents of a sign-in token, or None if it is forged or expired."""
    try:
        b, sig = authorization.removeprefix("Bearer ").split(".")
        if not hmac.compare_digest(sig, _sig(b)): return None
        p = json.loads(base64.urlsafe_b64decode(b + "=="))
        return p if p["exp"] >= time.time() else None
    except Exception:
        return None

def student_opt(authorization: str = Header("")):
    try:
        p = token_payload(authorization)
        if not p: return None
        with db() as c:
            s = c.one("select * from students where id=?", (p["sid"],))
            if p.get("j") and c.one("select 1 x from signed_out where j=?", (p["j"],)): return None   # signed out
        # a password change/reset or disabling the account bumps token_version and signs out old sessions
        if not s or s["disabled"] or s["token_version"] != p["v"]: return None
        return s
    except Exception:
        return None

def consent_ok(s: dict) -> bool:
    """A parent has agreed (see consent.py); verified teachers are adults and don't need it."""
    return bool(s.get("consent_at")) or (s.get("role") or "student") == "teacher"

def student_any(s=Depends(student_opt)):
    """Signed in, with or without a parent's consent (only for the consent screen, profile basics and deleting)."""
    if not s: raise HTTPException(401, "Please sign in")
    return s

def student_req(s=Depends(student_any)):
    if not consent_ok(s): raise HTTPException(403, "Ask your parent to approve your account first")
    return s

def premium_until(c, sid: int) -> float:
    return c.val("select max(valid_until) v from subs where student_id=?", (sid,)) or 0

def public(c, s: dict) -> dict:
    v = premium_until(c, s["id"])
    return {**{k: s[k] for k in ("id", "email", "name", "school", "grade", "board", "lang", "created")},
            "role": s.get("role") or "student", "premium": v > time.time(), "valid_until": v or None,
            "remind": bool(s.get("remind", 1)), "remind_hour": s.get("remind_hour") or 19, "referred": bool(s.get("referred_by")), "consent": consent_ok(s)}

# ---------- validation ----------
def clean_profile(name: str, school: str, grade: str, board: str, lang: str) -> dict:
    name, school = " ".join(name.split()), " ".join(school.split())
    if not 2 <= len(name) <= 80: raise HTTPException(400, "Enter your full name (2 to 80 characters)")
    if not 2 <= len(school) <= 120: raise HTTPException(400, "Enter your school name (2 to 120 characters)")
    if grade not in GRADES: raise HTTPException(400, "Choose your class: Std 8, 9 or 10")
    if board not in BOARDS: raise HTTPException(400, "Choose your board")
    if lang not in ("en", "mr"): raise HTTPException(400, "Choose English or Marathi")
    return {"name": name, "school": school, "grade": grade, "board": board, "lang": lang}

def check_new_password(pw: str):
    if not 8 <= len(pw) <= 128: raise HTTPException(400, "Password must be 8 to 128 characters")
    if pw.isdigit() or pw.isalpha(): raise HTTPException(400, "Use both letters and numbers in your password")

# ---------- sign-up / sign-in ----------
class RegisterIn(BaseModel):
    name: str; email: str; password: str; school: str; grade: str; board: str = "Maharashtra SSC"; lang: str = "en"; ref: str = ""
class LoginIn(BaseModel): email: str; password: str

_fails: dict = {}   # (email, address) and email -> recent failed sign-in times (per server process)
FAILS_PER_ADDRESS, FAILS_PER_EMAIL = 8, 50   # a stranger can lock an account only from their own address

REGISTER_PER_HOUR = int(os.getenv("REGISTER_PER_HOUR", "40"))     # per visitor address (a school lab shares one)
LOGIN_FAILS_PER_15MIN = int(os.getenv("LOGIN_FAILS_PER_15MIN", "40"))

@router.post("/auth/register")
def register(b: RegisterIn, request: Request):
    ip = limits.client_ip(request)
    limits.check("register", ip, REGISTER_PER_HOUR, 3600, "Too many new accounts from this network. Try again in an hour.")
    limits.count("register", ip)   # every attempt counts, so nobody can test thousands of emails for accounts
    email = b.email.strip().lower()
    if not EMAIL.match(email) or len(email) > 254: raise HTTPException(400, "Enter a valid email address")
    p = clean_profile(b.name, b.school, b.grade, b.board, b.lang); check_new_password(b.password)
    with db() as c:
        if c.one("select 1 x from students where email=?", (email,)):
            raise HTTPException(409, "An account with this email already exists. Sign in instead.")
        from .study import find_referrer
        ref = find_referrer(c, b.ref)   # checked first, so a wrong code doesn't half-create the account
        sid = c.val("insert into students(email,pw_hash,name,school,grade,board,lang,created,last_login,referred_by) values(?,?,?,?,?,?,?,?,?,?) returning id",
                    (email, hash_password(b.password), p["name"], p["school"], p["grade"], p["board"], p["lang"], now(), now(), ref))
        s = c.one("select * from students where id=?", (sid,))
        return {"token": make_token(s), "user": public(c, s)}

@router.post("/auth/logout")
def logout(authorization: str = Header("")):
    """Sign out: this device's sign-in stops working on the server too, not only in the browser."""
    p = token_payload(authorization)
    if p and p.get("j"):
        with db() as c:
            c.run("insert into signed_out(j, exp) values(?,?) on conflict(j) do nothing", (str(p["j"])[:32], p["exp"]))
            c.run("delete from signed_out where exp < ?", (time.time(),))
    return {"ok": True}

@router.post("/auth/login")
def login(b: LoginIn, request: Request):
    ip = limits.client_ip(request)
    limits.check("login", ip, LOGIN_FAILS_PER_15MIN, 900, "Too many wrong attempts from this network. Wait 15 minutes and try again.")
    email = b.email.strip().lower(); t = time.time()
    mine = [x for x in _fails.get((email, ip), []) if t - x < 900]; every = [x for x in _fails.get(email, []) if t - x < 900]
    if len(mine) >= FAILS_PER_ADDRESS or len(every) >= FAILS_PER_EMAIL:
        raise HTTPException(429, "Too many wrong attempts. Wait 15 minutes and try again.")
    with db() as c:
        s = c.one("select * from students where email=?", (email,))
        if not s or not check_password(b.password, s["pw_hash"]):
            _fails[(email, ip)] = mine + [t]; _fails[email] = every + [t]; limits.count("login", ip)
            if len(_fails) > 20000: _fails.clear()
            raise HTTPException(400, "Email or password is incorrect")
        if s["disabled"]: raise HTTPException(403, "This account is disabled. Contact your teacher or the admin.")
        _fails.pop((email, ip), None)
        c.run("update students set last_login=? where id=?", (now(), s["id"]))
        return {"token": make_token(s), "user": public(c, s)}

# ---------- profile ----------
class ProfileIn(BaseModel):
    name: str; school: str; grade: str | None = None; board: str = "Maharashtra SSC"; lang: str = "en"
class LangIn(BaseModel): lang: str
class PasswordIn(BaseModel): current: str; new: str

@router.get("/me")
def me(s=Depends(student_any)):
    with db() as c: return public(c, s)

@router.put("/me")
def update_me(b: ProfileIn, s=Depends(student_req)):
    # The class decides which content a student sees, so only the admin can change it (Admin > Students).
    if b.grade not in (None, s["grade"]):
        raise HTTPException(403, "Your class can only be changed by your teacher or the admin")
    p = clean_profile(b.name, b.school, s["grade"], b.board, b.lang)
    with db() as c:
        c.run("update students set name=?,school=?,grade=?,board=?,lang=? where id=?", (*p.values(), s["id"]))
        return public(c, c.one("select * from students where id=?", (s["id"],)))

@router.put("/me/lang")
def update_lang(b: LangIn, s=Depends(student_any)):
    if b.lang not in ("en", "mr"): raise HTTPException(400, "Choose English or Marathi")
    with db() as c:
        c.run("update students set lang=? where id=?", (b.lang, s["id"]))
        return public(c, c.one("select * from students where id=?", (s["id"],)))

@router.post("/me/password")
def change_password(b: PasswordIn, s=Depends(student_req)):
    if not check_password(b.current, s["pw_hash"]): raise HTTPException(400, "Your current password is incorrect")
    check_new_password(b.new)
    with db() as c:
        c.run("update students set pw_hash=?, token_version=token_version+1 where id=?", (hash_password(b.new), s["id"]))
        s = c.one("select * from students where id=?", (s["id"],))
        return {"token": make_token(s), "user": public(c, s)}   # this device stays signed in, others are signed out

# ---------- plans and purchase ----------
@router.get("/plans")
def plans(): return {"mode": "razorpay" if RZP_ID else "demo" if DEMO_PAY else "off", "plans": PLANS}

class CheckoutIn(BaseModel): plan: str
class PayIn(BaseModel): order_id: str; payment_id: str = ""; signature: str = ""

@router.post("/checkout")
def checkout(b: CheckoutIn, s=Depends(student_req)):
    p = PLANS.get(b.plan)
    if not p: raise HTTPException(400, "Unknown plan")
    if not RZP_ID and not DEMO_PAY: raise HTTPException(503, "Membership can't be bought yet. Please check back soon.")
    if RZP_ID:
        req = urllib.request.Request("https://api.razorpay.com/v1/orders", json.dumps({"amount": p["price"], "currency": "INR", "receipt": f"s{s['id']}-{int(time.time())}"}).encode(),
              {"Content-Type": "application/json", "Authorization": "Basic " + base64.b64encode(f"{RZP_ID}:{RZP_SECRET}".encode()).decode()})
        try: oid = json.load(urllib.request.urlopen(req, timeout=15))["id"]
        except Exception: raise HTTPException(502, "Payment provider is unavailable. Try again shortly.")
        mode = "razorpay"
    else:
        oid, mode = "demo_" + secrets.token_hex(8), "demo"
    with db() as c:
        c.run("insert into orders(id,student_id,plan,amount,created) values(?,?,?,?,?)", (oid, s["id"], b.plan, p["price"], now()))
    return {"mode": mode, "order_id": oid, "amount": p["price"], "key": RZP_ID}

@router.post("/checkout/verify")
def verify_payment(b: PayIn, s=Depends(student_req)):
    with db() as c:
        o = c.one("select * from orders where id=? and student_id=?", (b.order_id, s["id"]))
        if not o or o["status"] != "pending": raise HTTPException(400, "This order can't be confirmed")
        if RZP_ID:
            good = hmac.new(RZP_SECRET.encode(), f"{b.order_id}|{b.payment_id}".encode(), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(good, b.signature): raise HTTPException(400, "Payment couldn't be verified")
        elif not (DEMO_PAY and b.order_id.startswith("demo_")): raise HTTPException(400, "Payment couldn't be verified")
        # claim the order first, so two confirmations at the same moment can't both add membership
        if not c.run("update orders set status='paid' where id=? and status='pending'", (b.order_id,)).rowcount:
            raise HTTPException(400, "This order can't be confirmed")
        start = max(time.time(), premium_until(c, s["id"]))
        c.run("insert into subs(student_id,plan,valid_until) values(?,?,?)", (s["id"], o["plan"], start + PLANS[o["plan"]]["days"] * 86400))
        from .study import reward_referral
        reward_referral(c, s["id"])
        return public(c, c.one("select * from students where id=?", (s["id"],)))

# ---------- lessons, progress, stats ----------
def topic_grade(c, tid: int):
    return c.val("select s.grade g from topics t join chapters ch on ch.id=t.chapter_id join subjects s on s.id=ch.subject_id where t.id=?", (tid,))

def load_topic(c, tid: int, s) -> dict:
    t = c.one("select t.*, ch.number cn, ch.subject_id sid, su.grade grade from topics t join chapters ch on ch.id=t.chapter_id "
              "join subjects su on su.id=ch.subject_id where t.id=?", (tid,))
    if not t: raise HTTPException(404, "Topic not found")
    if t["grade"] != s["grade"]: raise HTTPException(403, f"This lesson is for Std {t['grade']} students")
    first = c.val("select min(number) m from chapters where subject_id=?", (t["sid"],))
    locked = t["cn"] != first and not (s and premium_until(c, s["id"]) > time.time())
    out = {"id": t["id"], "title_en": t["title_en"], "title_mr": t["title_mr"], "locked": locked,
           "n_cards": len(json.loads(t.get("cards") or "[]"))}
    if not locked:
        out.update(questions=json.loads(t["questions"] or "[]"), scenes=json.loads(t["scenes"] or "{}"),
                   lessons=[{k: l[k] for k in ("id", "lang", "video_url", "audio_url", "subs_url", "note_url")}
                            for l in signed_lessons(c.all("select id,lang,video,audio,subs,note from lessons where topic_id=? order by id", (tid,)))])
    return out

@router.get("/topics/{tid}")
def topic(tid: int, s=Depends(student_req)):
    with db() as c: return load_topic(c, tid, s)

class ProgIn(BaseModel):
    topic_id: int; watched: float | None = None; score: int | None = None; secs: float | None = None

@router.post("/progress")
def save_progress(b: ProgIn, s=Depends(student_req)):
    watched = min(max(b.watched or 0, 0), 1)
    score = None if b.score is None else min(max(b.score, 0), 100)
    with db() as c:
        g = topic_grade(c, b.topic_id)
        if g is None: raise HTTPException(404, "Topic not found")
        if g != s["grade"]: raise HTTPException(403, "This lesson isn't part of your class")
        old = c.one("select watched, score from progress where student_id=? and topic_id=?", (s["id"], b.topic_id))
        if old:
            c.run("update progress set watched=?, score=?, updated=? where student_id=? and topic_id=?",
                  (max(old["watched"] or 0, watched), old["score"] if score is None else score, now(), s["id"], b.topic_id))
        else:
            c.run("insert into progress(student_id,topic_id,watched,score,updated) values(?,?,?,?,?)", (s["id"], b.topic_id, watched, score, now()))
        secs = int(min(max(b.secs or 0, 0), 600))   # time since the last report, capped so an idle tab adds little
        c.run("insert into activity(student_id,day,secs) values(?,?,?) on conflict(student_id,day) do update set secs=activity.secs+excluded.secs",
              (s["id"], date.today().isoformat(), secs))
    return {"ok": True}

def student_stats(c, sid: int, grade: str) -> dict:
    """Progress over the topics of the student's current class."""
    rows = c.all("select s.id sid, s.name_en sn, s.name_mr sm, t.id tid, t.title_en, t.title_mr from topics t join chapters ch on ch.id=t.chapter_id "
                 "join subjects s on s.id=ch.subject_id where s.grade=? order by s.id, ch.number, t.ord", (grade,))
    pr = {r["topic_id"]: r for r in c.all("select * from progress where student_id=?", (sid,))}
    done, revise, subj = [], [], {}
    for r in rows:
        p = pr.get(r["tid"], {}); d = (p.get("watched") or 0) >= .9
        x = subj.setdefault(r["sid"], {"id": r["sid"], "name_en": r["sn"], "name_mr": r["sm"], "done": 0, "total": 0}); x["total"] += 1
        item = {"id": r["tid"], "title_en": r["title_en"], "title_mr": r["title_mr"], "subject_en": r["sn"], "subject_mr": r["sm"], "score": p.get("score")}
        if d: x["done"] += 1; done.append(item)
        if p.get("score") is not None and p["score"] < 70: revise.append(item)
    act = {r["day"]: r["secs"] or 0 for r in c.all("select day, secs from activity where student_id=?", (sid,))}; days = set(act)
    monday = date.today() - timedelta(days=date.today().weekday())
    week = [act.get((monday + timedelta(days=i)).isoformat(), 0) for i in range(7)]   # seconds studied, Monday to Sunday
    best, run, prev = 0, 0, None
    for d in sorted(days):
        cur = date.fromisoformat(d); run = run + 1 if prev and cur - prev == timedelta(days=1) else 1; best = max(best, run); prev = cur
    d0 = date.today() if date.today().isoformat() in days else date.today() - timedelta(days=1); streak = 0
    while d0.isoformat() in days: streak += 1; d0 -= timedelta(days=1)
    ids = {r["tid"] for r in rows}   # per-topic progress (watched share, last quiz score) for mastery boxes
    topics = {str(k): {"w": v.get("watched") or 0, "s": v.get("score"), "u": v.get("updated")} for k, v in pr.items() if k in ids}
    return {"completed": len(done), "total": len(rows), "streak": streak, "revise": revise, "done": done,
            "subjects": list(subj.values()), "topics": topics,
            "today": date.today().isoformat() in days, "week": week, "best_streak": best,
            "perfect": any(v.get("score") == 100 for v in pr.values())}   # studied today? (for the gentle streak reminder)

@router.get("/stats")
def stats(s=Depends(student_req)):
    with db() as c: return student_stats(c, s["id"], s["grade"])

# ---------- AI tutor ----------
class TutorIn(BaseModel): topic_id: int; question: str
_calls: dict = {}
AI_DAILY = 30   # AI tutor questions and step-by-step doubt solutions together, per student per day
AI_DAY_CAP = int(os.getenv("AI_DAY_CAP", "400"))   # for the whole app, so many free accounts can't run up the bill

def ai_quota(sid: int):
    k = (sid, date.today())
    for old in [x for x in _calls if x[1] != k[1]]: _calls.pop(old, None)
    _calls[k] = _calls.get(k, 0) + 1
    if _calls[k] > AI_DAILY: raise HTTPException(429, "Daily question limit reached. Try again tomorrow.")
    if sum(v for (_, d), v in _calls.items() if d == k[1]) > AI_DAY_CAP:
        _calls[k] -= 1; raise HTTPException(429, "The AI tutor has answered a lot of questions today. Please try again tomorrow.")

@router.post("/tutor")
def tutor(b: TutorIn, s=Depends(student_req)):
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key: return {"answer": None, "error": "The AI tutor isn't switched on yet."}
    ai_quota(s["id"])
    with db() as c: t = load_topic(c, b.topic_id, s)
    if t["locked"]: raise HTTPException(403, "Upgrade to unlock this topic")
    ctx = "\n".join(f"- {x.get('title_en','')}: {x.get('text_en','')}" for x in t["scenes"].get("scenes", []))
    system = (f"You are a friendly tutor for Maharashtra SSC Std {s['grade']} students. Topic: {t['title_en']}.\nLesson notes:\n{ctx}\n"
              "Answer only questions about this topic or its chapter, in simple steps. If off-topic, politely steer back. "
              f"Reply in {'Marathi' if s['lang']=='mr' else 'English'}. Keep it under 150 words. If unsure, say so.")
    body = {"model": os.getenv("TUTOR_MODEL", "claude-sonnet-5-5"), "max_tokens": 500, "system": system, "messages": [{"role": "user", "content": b.question[:500]}]}
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", json.dumps(body).encode(), {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    try: return {"answer": json.load(urllib.request.urlopen(req, timeout=40))["content"][0]["text"]}
    except Exception: return {"answer": None, "error": "The tutor couldn't answer right now. Try again."}
