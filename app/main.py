"""ConceptLab - Maharashtra SSC visual learning platform: API, admin API and the two web apps.
Data lives in PostgreSQL when DATABASE_URL is set (e.g. Neon), otherwise in data/app.db (SQLite)."""
import os, io, re, csv, json, time, uuid, shutil, secrets, string
from datetime import date, timedelta
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, Header, HTTPException, Depends, Response, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from .db import db, init, now, DATA, ROOT, PG
from .auth import (router as student_router, student_req, student_stats, hash_password, clean_profile, media_url, media_ok,
                   signed_lessons, topic_grade, GRADES)
from . import notify
from .community import router as community_router, doubt_photos, drop_photos
from .adminauth import admin
from . import study
from . import limits
from . import consent
from . import drm
from . import store
from . import reset as pwreset, site

MEDIA = DATA / "media"
MEDIA.mkdir(parents=True, exist_ok=True)
MAX_MB = int(os.getenv("MAX_UPLOAD_MB", "500"))
FILE_NAME = re.compile(r"^[0-9a-f]{32}\.[a-z0-9]{2,5}$")   # names the server gave uploaded files
VIDEO, SUBS, NOTE = {".mp4", ".webm"}, {".vtt"}, {".pdf", ".png", ".jpg", ".jpeg", ".webp"}
AUDIO = {".mp3", ".mpeg", ".mpga", ".m4a", ".aac", ".ogg", ".opus", ".wav"}
SAME_AS = {".mpeg": ".mp3", ".mpga": ".mp3"}   # MPEG audio: kept as .mp3 so it is served as audio/mpeg

init()
app = FastAPI(title="ConceptLab API")

# Browser safety settings on every response. The pages use inline scripts and click handlers, so scripts must
# allow 'unsafe-inline'; everything else is limited to this site, Google Fonts and Razorpay's checkout.
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline' https://checkout.razorpay.com https://*.razorpay.com https://player.vdocipher.com; "
       "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; "
       "img-src 'self' data: blob: https://*.razorpay.com; media-src 'self' blob:; "
       "connect-src 'self' https://fonts.googleapis.com https://fonts.gstatic.com https://*.razorpay.com https://*.amazonaws.com; "
       "frame-src https://*.razorpay.com https://player.vdocipher.com; worker-src 'self'; manifest-src 'self'; object-src 'none'; "
       "base-uri 'self'; form-action 'self'; frame-ancestors 'none'")

@app.middleware("http")
async def safety_headers(request: Request, call_next):
    r = await call_next(request)
    h = r.headers
    h.setdefault("X-Content-Type-Options", "nosniff")
    h.setdefault("X-Frame-Options", "DENY")
    h.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    h.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(), interest-cohort=()")
    if "text/html" in h.get("content-type", "") or request.url.path.endswith("sw.js"):
        h.setdefault("Content-Security-Policy", CSP)
        h.setdefault("Cache-Control", "no-cache")   # pages are re-checked each visit, so a new release shows at once
    if request.headers.get("x-forwarded-proto", request.url.scheme) == "https":
        h.setdefault("Strict-Transport-Security", "max-age=31536000")
    return r


# ---------- public ----------
@app.get("/api/ip")
def my_ip(request: Request):
    """The address the per-visitor limits see for you (to check they work behind your host's proxy)."""
    return {"ip": limits.client_ip(request)}

@app.get("/api/health")
def health():
    with db() as c: c.val("select 1 x")
    return {"ok": True, "db": "postgres" if PG else "sqlite"}

def content_tree(c, grade: str, admin_view=False):
    """Subjects > chapters > topics of one class. Students get counts; the admin also gets lessons and quiz questions."""
    subjects = c.all("select * from subjects where grade=? order by id", (grade,))
    chapters = c.all("select ch.* from chapters ch join subjects s on s.id=ch.subject_id where s.grade=? order by ch.subject_id, ch.number", (grade,))
    topics = c.all("select t.id, t.chapter_id, t.ord, t.title_en, t.title_mr, t.questions, t.scenes, t.cards from topics t join chapters ch on ch.id=t.chapter_id "
                   "join subjects s on s.id=ch.subject_id where s.grade=? order by t.chapter_id, t.ord, t.id", (grade,))
    lessons = c.all("select l.id, l.topic_id, l.lang, l.video, l.audio, l.subs, l.note, l.created from lessons l join topics t on t.id=l.topic_id "
                    "join chapters ch on ch.id=t.chapter_id join subjects s on s.id=ch.subject_id where s.grade=? order by l.id", (grade,))
    by_topic = {}
    for l in lessons: by_topic.setdefault(l["topic_id"], []).append(l)
    for t in topics:
        ls = by_topic.get(t["id"], [])
        # a topic is playable once it has a video: its own language video, or the shared one (lang "all") with voices
        t["langs"] = (",".join(sorted({l["lang"] for l in ls if l["video"] or l["audio"]})) or None) if any(l["video"] for l in ls) else None
        qs = json.loads(t["questions"] or "[]")
        t["questions"] = qs if admin_view else len(qs)
        cards = json.loads(t.pop("cards") or "[]"); t["cards"] = cards if admin_view else len(cards)
        t["visual"] = bool(json.loads(t.pop("scenes") or "{}").get("scenes"))   # has an animated visual lesson
        if admin_view: t["lessons"] = signed_lessons(ls)
    for ch in chapters: ch["topics"] = [t for t in topics if t["chapter_id"] == ch["id"]]
    for s in subjects: s["chapters"] = [ch for ch in chapters if ch["subject_id"] == s["id"]]
    return subjects

@app.get("/api/tree")
def tree(s=Depends(student_req)):
    """Only the subjects of the signed-in student's own class."""
    with db() as c: return content_tree(c, s["grade"])

@app.get("/media/{name}")
def media(name: str, e: int = 0, s: str = ""):
    """Lesson files need a signed, short-lived link (given only to students of that class and to the admin)."""
    if not FILE_NAME.match(name) or not media_ok(name, e, s): raise HTTPException(403, "This link has expired. Reload the lesson.")
    f = store.local(name)   # fetched back from storage if this server's disk lost it
    if not f: raise HTTPException(404, "File not found")
    return FileResponse(f, headers={"Cache-Control": "private, max-age=3600"})

# ---------- admin: content ----------
@app.get("/api/admin/check", dependencies=[Depends(admin)])
def admin_check(): return {"ok": True}

def import_manifest(subjects: list[dict], grade: str = "10") -> dict:
    """Create or update one class's subjects > chapters > topics (with quiz questions and scenes). Used for the demo content."""
    n = {"subjects": 0, "chapters": 0, "topics": 0}
    with db() as c:
        for s in subjects:
            sid = c.val("insert into subjects(grade,name_en,name_mr) values(?,?,?) on conflict(grade,name_en) do update set name_mr=excluded.name_mr returning id",
                        (grade, s["name_en"], s.get("name_mr", s["name_en"]))); n["subjects"] += 1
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

def _grade_counts(c) -> dict:
    out = {g: {"subjects": 0, "topics": 0, "lessons": 0} for g in GRADES}
    for r in c.all("select grade, count(*) n from subjects group by grade"): out.setdefault(r["grade"], {})["subjects"] = r["n"]
    for r in c.all("select s.grade, count(*) n from topics t join chapters ch on ch.id=t.chapter_id join subjects s on s.id=ch.subject_id group by s.grade"):
        out.setdefault(r["grade"], {})["topics"] = r["n"]
    for r in c.all("select s.grade, count(*) n from lessons l join topics t on t.id=l.topic_id join chapters ch on ch.id=t.chapter_id "
                   "join subjects s on s.id=ch.subject_id group by s.grade"):
        out.setdefault(r["grade"], {})["lessons"] = r["n"]
    return out

def _students_in(c, grade): return c.val("select count(*) n from students where grade=?", (grade,))

@app.get("/api/admin/content", dependencies=[Depends(admin)])
def admin_content(grade: str = "10"):
    if grade not in GRADES: raise HTTPException(400, "Choose Std 8, 9 or 10")
    with db() as c:
        return {"grade": grade, "grades": _grade_counts(c), "students": _students_in(c, grade), "subjects": content_tree(c, grade, admin_view=True)}

def _text(v: str, what: str, n=120) -> str:
    v = " ".join((v or "").split())
    if not 1 <= len(v) <= n: raise HTTPException(400, f"Enter the {what} (up to {n} characters)")
    return v

def _remove_files(rows):
    for r in rows:
        store.removed([r.get(k) for k in ("video", "audio", "subs", "note") if r.get(k) and FILE_NAME.match(r[k])])
    drm.remove_later([drm.vid_of(r.get("video")) for r in rows])   # protected videos are deleted at VdoCipher

LESSON_FILES = ("select l.video, l.audio, l.subs, l.note from lessons l join topics t on t.id=l.topic_id join chapters ch on ch.id=t.chapter_id "
                "join subjects s on s.id=ch.subject_id where ")

class SubjectIn(BaseModel): grade: str = "10"; name_en: str; name_mr: str = ""
class ChapterIn(BaseModel): number: int | None = None; title_en: str; title_mr: str = ""
class TopicIn(BaseModel): title_en: str; title_mr: str = ""

@app.post("/api/admin/subjects", dependencies=[Depends(admin)])
def add_subject(b: SubjectIn):
    if b.grade not in GRADES: raise HTTPException(400, "Choose Std 8, 9 or 10")
    en = _text(b.name_en, "subject name"); mr = " ".join(b.name_mr.split()) or en
    with db() as c:
        if c.one("select 1 x from subjects where grade=? and lower(name_en)=lower(?)", (b.grade, en)):
            raise HTTPException(409, f"Std {b.grade} already has a subject called {en}")
        return {"id": c.val("insert into subjects(grade,name_en,name_mr) values(?,?,?) returning id", (b.grade, en, mr))}

@app.put("/api/admin/subjects/{sid}", dependencies=[Depends(admin)])
def edit_subject(sid: int, b: SubjectIn):
    en = _text(b.name_en, "subject name"); mr = " ".join(b.name_mr.split()) or en
    with db() as c:
        old = c.one("select grade from subjects where id=?", (sid,))
        if not old: raise HTTPException(404, "Subject not found")
        if c.one("select 1 x from subjects where grade=? and lower(name_en)=lower(?) and id<>?", (old["grade"], en, sid)):
            raise HTTPException(409, f"Std {old['grade']} already has a subject called {en}")
        c.run("update subjects set name_en=?, name_mr=? where id=?", (en, mr, sid))
    return {"ok": True}

@app.delete("/api/admin/subjects/{sid}", dependencies=[Depends(admin)])
def delete_subject(sid: int):
    with db() as c:
        files = c.all(LESSON_FILES + "s.id=?", (sid,))
        if not c.run("delete from subjects where id=?", (sid,)).rowcount: raise HTTPException(404, "Subject not found")
    _remove_files(files); return {"ok": True}

@app.post("/api/admin/subjects/{sid}/chapters", dependencies=[Depends(admin)])
def add_chapter(sid: int, b: ChapterIn):
    en = _text(b.title_en, "chapter name", 160); mr = " ".join(b.title_mr.split()) or en
    with db() as c:
        if not c.one("select 1 x from subjects where id=?", (sid,)): raise HTTPException(404, "Subject not found")
        num = b.number or (c.val("select max(number) m from chapters where subject_id=?", (sid,)) or 0) + 1
        if not 1 <= num <= 999: raise HTTPException(400, "Chapter number must be 1 to 999")
        if c.one("select 1 x from chapters where subject_id=? and number=?", (sid, num)):
            raise HTTPException(409, f"This subject already has a chapter {num}")
        return {"id": c.val("insert into chapters(subject_id,number,title_en,title_mr) values(?,?,?,?) returning id", (sid, num, en, mr))}

@app.put("/api/admin/chapters/{cid}", dependencies=[Depends(admin)])
def edit_chapter(cid: int, b: ChapterIn):
    en = _text(b.title_en, "chapter name", 160); mr = " ".join(b.title_mr.split()) or en
    with db() as c:
        old = c.one("select subject_id, number from chapters where id=?", (cid,))
        if not old: raise HTTPException(404, "Chapter not found")
        num = b.number or old["number"]
        if not 1 <= num <= 999: raise HTTPException(400, "Chapter number must be 1 to 999")
        if c.one("select 1 x from chapters where subject_id=? and number=? and id<>?", (old["subject_id"], num, cid)):
            raise HTTPException(409, f"This subject already has a chapter {num}")
        c.run("update chapters set number=?, title_en=?, title_mr=? where id=?", (num, en, mr, cid))
    return {"ok": True}

@app.delete("/api/admin/chapters/{cid}", dependencies=[Depends(admin)])
def delete_chapter(cid: int):
    with db() as c:
        files = c.all(LESSON_FILES + "ch.id=?", (cid,))
        if not c.run("delete from chapters where id=?", (cid,)).rowcount: raise HTTPException(404, "Chapter not found")
    _remove_files(files); return {"ok": True}

class OrderIn(BaseModel): ids: list[int]

def _same_set(ids: list, rows: list, what: str):
    if len(ids) != len(set(ids)) or set(ids) != {r["id"] for r in rows}:
        raise HTTPException(400, f"The list of {what} changed. Reload the page and try again")

@app.put("/api/admin/subjects/{sid}/chapter-order", dependencies=[Depends(admin)])
def order_chapters(sid: int, b: OrderIn):
    """Dragging chapters renumbers them: the subject keeps its chapter numbers, handed out in the new order."""
    with db() as c:
        if not c.one("select 1 x from subjects where id=?", (sid,)): raise HTTPException(404, "Subject not found")
        rows = c.all("select id, number from chapters where subject_id=? order by number", (sid,))
        _same_set(b.ids, rows, "chapters")
        for i, cid in enumerate(b.ids): c.run("update chapters set number=? where id=?", (-1 - i, cid))  # dodge unique(subject, number)
        for cid, r in zip(b.ids, rows): c.run("update chapters set number=? where id=?", (r["number"], cid))
    return {"ok": True}

@app.put("/api/admin/chapters/{cid}/topic-order", dependencies=[Depends(admin)])
def order_topics(cid: int, b: OrderIn):
    with db() as c:
        if not c.one("select 1 x from chapters where id=?", (cid,)): raise HTTPException(404, "Chapter not found")
        _same_set(b.ids, c.all("select id from topics where chapter_id=?", (cid,)), "topics")
        for i, tid in enumerate(b.ids, 1): c.run("update topics set ord=? where id=?", (i, tid))
    return {"ok": True}

@app.post("/api/admin/chapters/{cid}/topics", dependencies=[Depends(admin)])
def add_topic(cid: int, b: TopicIn):
    en = _text(b.title_en, "topic name", 160); mr = " ".join(b.title_mr.split()) or en
    with db() as c:
        if not c.one("select 1 x from chapters where id=?", (cid,)): raise HTTPException(404, "Chapter not found")
        if c.one("select 1 x from topics where chapter_id=? and lower(title_en)=lower(?)", (cid, en)):
            raise HTTPException(409, f"This chapter already has a topic called {en}")
        ord_ = (c.val("select max(ord) m from topics where chapter_id=?", (cid,)) or 0) + 1
        return {"id": c.val("insert into topics(chapter_id,ord,title_en,title_mr,questions,scenes) values(?,?,?,?,'[]','{}') returning id",
                            (cid, ord_, en, mr))}

@app.put("/api/admin/topics/{tid}", dependencies=[Depends(admin)])
def edit_topic(tid: int, b: TopicIn):
    en = _text(b.title_en, "topic name", 160); mr = " ".join(b.title_mr.split()) or en
    with db() as c:
        old = c.one("select chapter_id from topics where id=?", (tid,))
        if not old: raise HTTPException(404, "Topic not found")
        if c.one("select 1 x from topics where chapter_id=? and lower(title_en)=lower(?) and id<>?", (old["chapter_id"], en, tid)):
            raise HTTPException(409, f"This chapter already has a topic called {en}")
        c.run("update topics set title_en=?, title_mr=? where id=?", (en, mr, tid))
    return {"ok": True}

@app.delete("/api/admin/topics/{tid}", dependencies=[Depends(admin)])
def delete_topic(tid: int):
    with db() as c:
        files = c.all(LESSON_FILES + "t.id=?", (tid,))
        if not c.run("delete from topics where id=?", (tid,)).rowcount: raise HTTPException(404, "Topic not found")
    _remove_files(files); return {"ok": True}

class QuizIn(BaseModel): questions: list[dict]

@app.put("/api/admin/topics/{tid}/questions", dependencies=[Depends(admin)])
def save_questions(tid: int, b: QuizIn):
    """Each question: q {en, mr?}, options {en: [4], mr?: [4]}, answer 0-3, explanation {en?, mr?}."""
    clean = []
    for i, x in enumerate(b.questions[:30], 1):
        tx = lambda v: " ".join(str(v or "").split())[:400]
        q, o, e = x.get("q") or {}, x.get("options") or {}, x.get("explanation") or {}
        if not tx(q.get("en")): raise HTTPException(400, f"Question {i}: write the question in English")
        oe = [tx(v) for v in (o.get("en") or [])]
        if len(oe) != 4 or not all(oe): raise HTTPException(400, f"Question {i}: fill in all 4 options in English")
        try: ans = int(x.get("answer"))
        except (TypeError, ValueError): ans = -1
        if ans not in range(4): raise HTTPException(400, f"Question {i}: choose the correct option")
        item = {"q": {"en": tx(q.get("en"))}, "options": {"en": oe}, "answer": ans, "explanation": {}}
        if tx(q.get("mr")): item["q"]["mr"] = tx(q.get("mr"))
        om = [tx(v) for v in (o.get("mr") or [])]
        if len(om) == 4 and all(om): item["options"]["mr"] = om
        for k in ("en", "mr"):
            if tx(e.get(k)): item["explanation"][k] = tx(e.get(k))
        clean.append(item)
    with db() as c:
        if not c.run("update topics set questions=? where id=?", (json.dumps(clean, ensure_ascii=False), tid)).rowcount:
            raise HTTPException(404, "Topic not found")
    return {"ok": True, "questions": len(clean)}

def save(f: UploadFile | None, allowed: set) -> str | None:
    if not f or not f.filename: return None
    ext = Path(f.filename).suffix.lower()
    if ext not in allowed: raise HTTPException(400, f"{f.filename}: allowed types {sorted(allowed)}")
    if allowed is AUDIO: ext = SAME_AS.get(ext, ext)
    name = f"{uuid.uuid4().hex}{ext}"
    with open(MEDIA / name, "wb") as out: shutil.copyfileobj(f.file, out)
    if (MEDIA / name).stat().st_size > MAX_MB * 1024 * 1024:
        (MEDIA / name).unlink(); raise HTTPException(413, f"File larger than {MAX_MB} MB")
    store.saved(name)
    return name

@app.post("/api/topics/{tid}/lessons", dependencies=[Depends(admin)])
def upload_lesson(tid: int, lang: str = Form(...), video: UploadFile | None = File(None), audio: UploadFile | None = File(None),
                  subs: UploadFile | None = File(None), note: UploadFile | None = File(None)):
    """lang "all": the one video both languages share. lang "en"/"mr": that language's voice recording (played over the
    shared video), subtitles and note, or a separate full video in that language. Files not sent are kept."""
    has = lambda f: bool(f and f.filename)
    if lang not in ("en", "mr", "all"): raise HTTPException(400, "lang must be en, mr or all")
    if lang == "all" and (not has(video) or has(audio) or has(subs) or has(note)):
        raise HTTPException(400, "Choose the video. Voices, subtitles and notes are uploaded per language")
    if not any(map(has, (video, audio, subs, note))): raise HTTPException(400, "Choose a file to upload")
    with db() as c:
        g = topic_grade(c, tid)
        if g is None: raise HTTPException(404, "Topic not found")
    new = {"video": save(video, VIDEO), "audio": save(audio, AUDIO), "subs": save(subs, SUBS), "note": save(note, NOTE)}
    return _put_lesson(tid, lang, new)

def _put_lesson(tid: int, lang: str, new: dict) -> dict:
    with db() as c:
        g = topic_grade(c, tid)
        if g is None: raise HTTPException(404, "Topic not found")
        old = c.all("select video, audio, subs, note from lessons where topic_id=? and lang=?", (tid, lang))
        o = old[0] if old else {}
        row = {k: new[k] or o.get(k) for k in new}
        if new["video"] and not new["audio"]: row["audio"] = None   # a full video in this language replaces the voice
        if new["audio"] and not new["video"]: row["video"] = None   # a voice plays over the shared video
        c.run("delete from lessons where topic_id=? and lang=?", (tid, lang))  # one row per language; re-upload replaces
        c.run("insert into lessons(topic_id,lang,video,audio,subs,note,created) values(?,?,?,?,?,?,?)",
              (tid, lang, row["video"], row["audio"], row["subs"], row["note"], now()))
    kept = set(row.values())
    _remove_files([{k: v for k, v in r.items() if v not in kept} for r in old])
    return {"ok": True, "grade": g, "audio_url": media_url(row["audio"]),
            "video_url": None if drm.vid_of(row["video"]) else media_url(row["video"])}

class AttachIn(BaseModel): topic_id: int; lang: str; video_id: str

@app.post("/api/admin/drm/attach", dependencies=[Depends(admin)])
def attach_protected(b: AttachIn):
    """After the browser sent a video to VdoCipher: make it the lesson's video (replacing any old one)."""
    if b.lang not in ("en", "mr", "all"): raise HTTPException(400, "lang must be en, mr or all")
    if not re.fullmatch(r"[0-9a-f]{16,64}", b.video_id): raise HTTPException(400, "Unknown video")
    drm.vdo("GET", f"/videos/{b.video_id}")   # must exist in our VdoCipher account
    return _put_lesson(b.topic_id, b.lang, {"video": drm.PREFIX + b.video_id, "audio": None, "subs": None, "note": None})

@app.delete("/api/lessons/{lid}", dependencies=[Depends(admin)])
def delete_lesson(lid: int):
    with db() as c:
        files = c.all("select video, audio, subs, note from lessons where id=?", (lid,))
        c.run("delete from lessons where id=?", (lid,))
    _remove_files(files); return {"ok": True}

# ---------- admin: students ----------
STUDENT_COLS = ("s.id, s.email, s.name, s.school, s.grade, s.board, s.lang, s.created, s.last_login, s.disabled, s.role, s.consent_at, "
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
            "content_by_grade": _grade_counts(c),
            "db": "postgres" if PG else "sqlite", "storage": store.on(), "mail": consent.mail_ready(),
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
    # a cell starting with = + - @ would run as a formula in Excel: start such cells with an apostrophe
    safe = lambda v: "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r") else v
    w.writerow(["ID", "Name", "Email", "School", "Class", "Board", "Language", "Joined", "Last sign-in", "Last active",
                "Topics completed", "Premium", "Premium until", "Disabled"])
    for r in rows:
        w.writerow([r["id"], safe(r["name"]), safe(r["email"]), safe(r["school"]), f"Std {r['grade']}", r["board"], "Marathi" if r["lang"] == "mr" else "English",
                    fmt(r["created"]), fmt(r["last_login"]), r["last_active"] or "", r["completed"], "Yes" if r["premium"] else "No",
                    fmt(r["valid_until"]), "Yes" if r["disabled"] else "No"])
    return Response("﻿" + buf.getvalue(), media_type="text/csv; charset=utf-8",   # BOM so Excel shows Marathi correctly
                    headers={"Content-Disposition": f'attachment; filename="students-{date.today().isoformat()}.csv"'})

@app.get("/api/admin/students/{sid}", dependencies=[Depends(admin)])
def student_detail(sid: int):
    with db() as c:
        r = c.one(f"select {STUDENT_COLS} from students s where s.id=?", (sid,))
        if not r: raise HTTPException(404, "Student not found")
        return {"student": _row(r), "stats": student_stats(c, sid, r["grade"]),
                "days": [x["day"] for x in c.all("select day from activity where student_id=? order by day desc limit 60", (sid,))],
                "orders": c.all("select id, plan, amount, status, created from orders where student_id=? order by created desc", (sid,)),
                "consents": c.all("select parent_name, relation, contact, method, created, approved from consents where student_id=? order by id desc limit 5", (sid,))}

class AdminStudentIn(BaseModel):
    name: str; school: str; grade: str; board: str = "Maharashtra SSC"; lang: str = "en"; disabled: bool = False
    role: str | None = None   # 'student' or 'teacher' (verified teacher in the community); None keeps it

@app.put("/api/admin/students/{sid}", dependencies=[Depends(admin)])
def admin_update_student(sid: int, b: AdminStudentIn):
    p = clean_profile(b.name, b.school, b.grade, b.board, b.lang)
    if b.role not in (None, "student", "teacher"): raise HTTPException(400, "Role must be student or teacher")
    with db() as c:
        old = c.one("select disabled, role from students where id=?", (sid,))
        if not old: raise HTTPException(404, "Student not found")
        bump = 1 if bool(old["disabled"]) != b.disabled else 0   # disabling signs the student out everywhere
        c.run("update students set name=?,school=?,grade=?,board=?,lang=?,disabled=?,role=?,token_version=token_version+? where id=?",
              (*p.values(), int(b.disabled), b.role or old["role"] or "student", bump, sid))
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

# ---------- community moderation ----------
@app.get("/api/admin/community", dependencies=[Depends(admin)])
def admin_community(grade: str = "", q: str = "", page: int = 1):
    page = max(page, 1); per = 25; where, args = [], []
    if grade: where.append("d.grade = ?"); args.append(grade)
    if q.strip():
        like = f"%{q.strip().lower()[:80]}%"
        where.append("(lower(d.title) like ? or lower(d.body) like ? or lower(st.name) like ? or lower(st.email) like ?)"); args += [like] * 4
    w = (" where " + " and ".join(where)) if where else ""
    with db() as c:
        total = c.val(f"select count(*) n from doubts d join students st on st.id=d.student_id{w}", args)
        rows = c.all("select d.id, d.title, d.body, d.grade, d.created, d.best_answer, st.id author_id, st.name author, st.email, st.role, "
                     "su.name_en subject, (select count(*) from answers a where a.doubt_id=d.id) answers "
                     f"from doubts d join students st on st.id=d.student_id left join subjects su on su.id=d.subject_id{w} "
                     "order by d.created desc limit ? offset ?", (*args, per, (page - 1) * per))
        counts = {"doubts": c.val("select count(*) n from doubts"), "answers": c.val("select count(*) n from answers"),
                  "teachers": c.val("select count(*) n from students where role='teacher'"),
                  "unanswered": c.val("select count(*) n from doubts d where not exists (select 1 from answers a where a.doubt_id=d.id)")}
    return {"total": total, "page": page, "per": per, "rows": rows, "counts": counts}

@app.get("/api/admin/community/{did}", dependencies=[Depends(admin)])
def admin_doubt(did: int):
    with db() as c:
        d = c.one("select d.*, st.name author, st.email, st.role, su.name_en subject from doubts d join students st on st.id=d.student_id "
                  "left join subjects su on su.id=d.subject_id where d.id=?", (did,))
        if not d: raise HTTPException(404, "Doubt not found")
        d["answer_list"] = c.all("select a.id, a.body, a.photo, a.created, st.id author_id, st.name author, st.email, st.role from answers a "
                                 "join students st on st.id=a.student_id where a.doubt_id=? order by a.created", (did,))
    d["photo_url"] = media_url(d["photo"])
    for a in d["answer_list"]: a["photo_url"] = media_url(a["photo"])
    return d

@app.delete("/api/admin/community/{did}/ai", dependencies=[Depends(admin)])
def admin_delete_ai(did: int):
    """Remove a wrong AI solution; students can ask for a new one."""
    with db() as c:
        if not c.run("update doubts set ai_answer=null, ai_at=null where id=?", (did,)).rowcount: raise HTTPException(404, "Doubt not found")
    return {"ok": True}

@app.delete("/api/admin/community/{did}", dependencies=[Depends(admin)])
def admin_delete_doubt(did: int):
    with db() as c:
        if not c.one("select 1 x from doubts where id=?", (did,)): raise HTTPException(404, "Doubt not found")
        names = doubt_photos(c, did)
        c.run("delete from doubts where id=?", (did,))   # its answers go with it
        drop_photos(c, names)
    return {"ok": True}

@app.delete("/api/admin/community/answers/{aid}", dependencies=[Depends(admin)])
def admin_delete_answer(aid: int):
    with db() as c:
        a = c.one("select doubt_id, photo from answers where id=?", (aid,))
        if not a: raise HTTPException(404, "Answer not found")
        c.run("update doubts set best_answer=null where id=? and best_answer=?", (a["doubt_id"], aid))
        c.run("delete from answers where id=?", (aid,))
        drop_photos(c, [a["photo"]])
    return {"ok": True}

# ---------- student API, demo content, static files ----------
app.include_router(student_router)
app.include_router(community_router)
app.include_router(study.router)
app.include_router(study.admin_router)
app.include_router(notify.router)
app.include_router(notify.admin_router)
study.start_reminders()
store.start_backup()

with db() as _c:
    _empty = not _c.one("select 1 x from subjects")
if _empty and os.getenv("SEED_DEMO", "1") == "1":
    from .seed import load
    load()

app.include_router(drm.router)
app.include_router(pwreset.router)
app.include_router(site.router)
app.include_router(drm.admin_router)
app.include_router(consent.router)
app.include_router(consent.admin_router)
app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
