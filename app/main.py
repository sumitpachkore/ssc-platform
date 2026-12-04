"""ConceptLab - Maharashtra SSC visual learning platform: API, admin API and the two web apps.
Data lives in PostgreSQL when DATABASE_URL is set (e.g. Neon), otherwise in data/app.db (SQLite)."""
import os, io, csv, json, time, uuid, shutil, secrets, string
from datetime import date, timedelta
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, Header, HTTPException, Depends, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from .db import db, init, now, DATA, ROOT, PG
from .auth import router as student_router, public, student_stats, hash_password, clean_profile, premium_until

MEDIA = DATA / "media"
MEDIA.mkdir(parents=True, exist_ok=True)
TOKEN = os.getenv("ADMIN_TOKEN", "").strip()
if not TOKEN:  # never fall back to a guessable default: make a one-off password and print it
    TOKEN = secrets.token_urlsafe(16)
    print(f"[WARN] ADMIN_TOKEN is not set. Admin password for this run: {TOKEN}")
MAX_MB = int(os.getenv("MAX_UPLOAD_MB", "500"))
VIDEO, SUBS, NOTE = {".mp4", ".webm"}, {".vtt"}, {".pdf", ".png", ".jpg", ".jpeg", ".webp"}

init()
app = FastAPI(title="ConceptLab API")

# ---------- admin auth ----------
_admin_fails: list = []

def admin(x_admin_token: str = Header("")):
    t = time.time(); _admin_fails[:] = [x for x in _admin_fails if t - x < 900]
    if len(_admin_fails) >= 20: raise HTTPException(429, "Too many wrong admin passwords. Wait 15 minutes.")
    if not secrets.compare_digest(x_admin_token.encode(), TOKEN.encode()):
        _admin_fails.append(t); raise HTTPException(401, "Wrong admin password")

# ---------- public ----------
@app.get("/api/health")
def health():
    with db() as c: c.val("select 1 x")
    return {"ok": True, "db": "postgres" if PG else "sqlite"}

def content_tree(c, with_lessons=False):
    subjects = c.all("select * from subjects order by id")
    chapters = c.all("select * from chapters order by subject_id, number")
    topics = c.all("select id, chapter_id, ord, title_en, title_mr, questions from topics order by chapter_id, ord, id")
    lessons = c.all("select id, topic_id, lang, video, subs, note, created from lessons order by id")
    by_topic = {}
    for l in lessons: by_topic.setdefault(l["topic_id"], []).append(l)
    for t in topics:
        ls = by_topic.get(t["id"], [])
        t["langs"] = ",".join(sorted({l["lang"] for l in ls})) or None
        t["questions"] = len(json.loads(t["questions"] or "[]"))
        if with_lessons: t["lessons"] = ls
    for ch in chapters: ch["topics"] = [t for t in topics if t["chapter_id"] == ch["id"]]
    for s in subjects: s["chapters"] = [ch for ch in chapters if ch["subject_id"] == s["id"]]
    return subjects

@app.get("/api/tree")
def tree():
    with db() as c: return content_tree(c)

# ---------- admin: content ----------
class Manifest(BaseModel):
    subjects: list[dict]

@app.get("/api/admin/check", dependencies=[Depends(admin)])
def admin_check(): return {"ok": True}

@app.post("/api/import", dependencies=[Depends(admin)])
def import_manifest(m: Manifest):
    """Create or update subjects > chapters > topics (+ quiz questions and scenes) from one JSON manifest."""
    n = {"subjects": 0, "chapters": 0, "topics": 0}
    with db() as c:
        for s in m.subjects:
            sid = c.val("insert into subjects(name_en,name_mr) values(?,?) on conflict(name_en) do update set name_mr=excluded.name_mr returning id",
                        (s["name_en"], s.get("name_mr", s["name_en"]))); n["subjects"] += 1
            for ch in s.get("chapters", []):
                cid = c.val("insert into chapters(subject_id,number,title_en,title_mr) values(?,?,?,?) on conflict(subject_id,number) "
                            "do update set title_en=excluded.title_en, title_mr=excluded.title_mr returning id",
                            (sid, ch["number"], ch["title_en"], ch.get("title_mr", ch["title_en"]))); n["chapters"] += 1
                for i, tp in enumerate(ch.get("topics", []), 1):
                    c.run("insert into topics(chapter_id,ord,title_en,title_mr,questions,scenes) values(?,?,?,?,?,?) on conflict(chapter_id,title_en) "
                          "do update set ord=excluded.ord, title_mr=excluded.title_mr, questions=excluded.questions, scenes=excluded.scenes",
                          (cid, i, tp["title_en"], tp.get("title_mr", tp["title_en"]), json.dumps(tp.get("questions", []), ensure_ascii=False),
                           json.dumps(tp.get("scenes", {}), ensure_ascii=False))); n["topics"] += 1
    return n

@app.get("/api/admin/content", dependencies=[Depends(admin)])
def admin_content():
    with db() as c: return content_tree(c, with_lessons=True)

def save(f: UploadFile | None, allowed: set) -> str | None:
    if not f or not f.filename: return None
    ext = Path(f.filename).suffix.lower()
    if ext not in allowed: raise HTTPException(400, f"{f.filename}: allowed types {sorted(allowed)}")
    name = f"{uuid.uuid4().hex}{ext}"
    with open(MEDIA / name, "wb") as out: shutil.copyfileobj(f.file, out)
    if (MEDIA / name).stat().st_size > MAX_MB * 1024 * 1024:
        (MEDIA / name).unlink(); raise HTTPException(413, f"File larger than {MAX_MB} MB")
    return name

@app.post("/api/topics/{tid}/lessons", dependencies=[Depends(admin)])
def upload_lesson(tid: int, lang: str = Form(...), video: UploadFile = File(...),
                  subs: UploadFile | None = File(None), note: UploadFile | None = File(None)):
    if lang not in ("en", "mr"): raise HTTPException(400, "lang must be en or mr")
    with db() as c:
        if not c.one("select 1 x from topics where id=?", (tid,)): raise HTTPException(404, "Topic not found")
    v, s, n = save(video, VIDEO), save(subs, SUBS), save(note, NOTE)
    with db() as c:
        c.run("delete from lessons where topic_id=? and lang=?", (tid, lang))  # one lesson per language; re-upload replaces
        c.run("insert into lessons(topic_id,lang,video,subs,note,created) values(?,?,?,?,?,?)", (tid, lang, v, s, n, now()))
    return {"ok": True, "video": f"/media/{v}"}

@app.delete("/api/lessons/{lid}", dependencies=[Depends(admin)])
def delete_lesson(lid: int):
    with db() as c: c.run("delete from lessons where id=?", (lid,))
    return {"ok": True}

# ---------- admin: students ----------
STUDENT_COLS = ("s.id, s.email, s.name, s.school, s.grade, s.board, s.lang, s.created, s.last_login, s.disabled, "
                "(select max(valid_until) from subs where student_id=s.id) valid_until, "
                "(select count(*) from progress p where p.student_id=s.id and p.watched >= 0.9) completed, "
                "(select max(day) from activity a where a.student_id=s.id) last_active")

def _filters(q: str, grade: str, school: str):
    where, args = [], []
    if q.strip():
        like = f"%{q.strip().lower()}%"
        where.append("(lower(s.name) like ? or lower(s.email) like ? or lower(s.school) like ?)"); args += [like, like, like]
    if grade: where.append("s.grade = ?"); args.append(grade)
    if school: where.append("lower(s.school) = ?"); args.append(school.strip().lower())
    return (" where " + " and ".join(where)) if where else "", args

def _row(r):
    r["premium"] = bool(r.get("valid_until") and r["valid_until"] > time.time()); r["disabled"] = bool(r["disabled"]); return r

@app.get("/api/admin/overview", dependencies=[Depends(admin)])
def overview():
    t, today = time.time(), date.today()
    with db() as c:
        return {
            "students": c.val("select count(*) n from students"),
            "new_7d": c.val("select count(*) n from students where created >= ?", (t - 7 * 86400,)),
            "active_today": c.val("select count(distinct student_id) n from activity where day = ?", (today.isoformat(),)),
            "active_7d": c.val("select count(distinct student_id) n from activity where day >= ?", ((today - timedelta(days=6)).isoformat(),)),
            "premium": c.val("select count(distinct student_id) n from subs where valid_until > ?", (t,)),
            "by_grade": c.all("select grade, count(*) n from students group by grade order by grade"),
            "top_schools": c.all("select max(school) school, count(*) n from students group by lower(school) order by n desc, school limit 8"),
            "signups_14d": c.all("select created from students where created >= ?", (t - 14 * 86400,)),
            "recent": [_row(r) for r in c.all(f"select {STUDENT_COLS} from students s order by s.created desc limit 6")],
            "content": {"subjects": c.val("select count(*) n from subjects"), "chapters": c.val("select count(*) n from chapters"),
                        "topics": c.val("select count(*) n from topics"), "lessons": c.val("select count(*) n from lessons")},
            "db": "postgres" if PG else "sqlite",
        }

@app.get("/api/admin/students", dependencies=[Depends(admin)])
def students(q: str = "", grade: str = "", school: str = "", page: int = 1, per: int = 25):
    per = min(max(per, 5), 100); page = max(page, 1)
    where, args = _filters(q, grade, school)
    with db() as c:
        total = c.val(f"select count(*) n from students s{where}", args)
        rows = c.all(f"select {STUDENT_COLS} from students s{where} order by s.created desc limit ? offset ?", (*args, per, (page - 1) * per))
        schools = [r["school"] for r in c.all("select max(school) school from students group by lower(school) order by max(school)")]
    return {"total": total, "page": page, "per": per, "rows": [_row(r) for r in rows], "schools": schools}

@app.get("/api/admin/students.csv", dependencies=[Depends(admin)])
def students_csv(q: str = "", grade: str = "", school: str = ""):
    where, args = _filters(q, grade, school)
    with db() as c: rows = [_row(r) for r in c.all(f"select {STUDENT_COLS} from students s{where} order by s.created desc", args)]
    fmt = lambda ts: time.strftime("%Y-%m-%d %H:%M", time.localtime(ts)) if ts else ""
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["ID", "Name", "Email", "School", "Class", "Board", "Language", "Joined", "Last sign-in", "Last active",
                "Topics completed", "Premium", "Premium until", "Disabled"])
    for r in rows:
        w.writerow([r["id"], r["name"], r["email"], r["school"], f"Std {r['grade']}", r["board"], "Marathi" if r["lang"] == "mr" else "English",
                    fmt(r["created"]), fmt(r["last_login"]), r["last_active"] or "", r["completed"], "Yes" if r["premium"] else "No",
                    fmt(r["valid_until"]), "Yes" if r["disabled"] else "No"])
    return Response("﻿" + buf.getvalue(), media_type="text/csv; charset=utf-8",   # BOM so Excel shows Marathi correctly
                    headers={"Content-Disposition": f'attachment; filename="students-{date.today().isoformat()}.csv"'})

@app.get("/api/admin/students/{sid}", dependencies=[Depends(admin)])
def student_detail(sid: int):
    with db() as c:
        r = c.one(f"select {STUDENT_COLS} from students s where s.id=?", (sid,))
        if not r: raise HTTPException(404, "Student not found")
        return {"student": _row(r), "stats": student_stats(c, sid),
                "days": [x["day"] for x in c.all("select day from activity where student_id=? order by day desc limit 60", (sid,))],
                "orders": c.all("select id, plan, amount, status, created from orders where student_id=? order by created desc", (sid,))}

class AdminStudentIn(BaseModel):
    name: str; school: str; grade: str; board: str = "Maharashtra SSC"; lang: str = "en"; disabled: bool = False

@app.put("/api/admin/students/{sid}", dependencies=[Depends(admin)])
def admin_update_student(sid: int, b: AdminStudentIn):
    p = clean_profile(b.name, b.school, b.grade, b.board, b.lang)
    with db() as c:
        old = c.one("select disabled from students where id=?", (sid,))
        if not old: raise HTTPException(404, "Student not found")
        bump = 1 if bool(old["disabled"]) != b.disabled else 0   # disabling signs the student out everywhere
        c.run("update students set name=?,school=?,grade=?,board=?,lang=?,disabled=?,token_version=token_version+? where id=?",
              (*p.values(), int(b.disabled), bump, sid))
    return student_detail(sid)

@app.post("/api/admin/students/{sid}/reset-password", dependencies=[Depends(admin)])
def admin_reset_password(sid: int):
    alphabet = string.ascii_lowercase.replace("l", "") + "23456789"
    while True:   # 10 characters, always letters and digits, no look-alike l/0/1
        temp = "".join(secrets.choice(alphabet) for _ in range(10))
        if any(ch.isdigit() for ch in temp) and any(ch.isalpha() for ch in temp): break
    with db() as c:
        if not c.one("select 1 x from students where id=?", (sid,)): raise HTTPException(404, "Student not found")
        c.run("update students set pw_hash=?, token_version=token_version+1 where id=?", (hash_password(temp), sid))
    return {"password": temp}

# ---------- student API, demo content, static files ----------
app.include_router(student_router)

with db() as _c:
    _empty = not _c.one("select 1 x from subjects")
if _empty and os.getenv("SEED_DEMO", "1") == "1":
    from .seed import load
    load()

app.mount("/media", StaticFiles(directory=MEDIA), name="media")
app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
