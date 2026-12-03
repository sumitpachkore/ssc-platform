"""SSC Visual Learning - content platform API (MVP).
SQLite + local disk for now; swap for PostgreSQL + S3/CDN in production (see README)."""
import os, json, sqlite3, secrets, uuid, shutil
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, Header, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.getenv("DATA_DIR", ROOT / "data"))
MEDIA = DATA / "media"
MEDIA.mkdir(parents=True, exist_ok=True)
TOKEN = os.getenv("ADMIN_TOKEN", "").strip()
if not TOKEN:  # never fall back to a guessable default: make a one-off password and print it
    TOKEN = secrets.token_urlsafe(16)
    print(f"[WARN] ADMIN_TOKEN is not set. Admin password for this run: {TOKEN}")
MAX_MB = int(os.getenv("MAX_UPLOAD_MB", "500"))
VIDEO, SUBS, NOTE = {".mp4", ".webm"}, {".vtt"}, {".pdf", ".png", ".jpg", ".jpeg", ".webp"}

SCHEMA = """
create table if not exists subjects(id integer primary key, name_en text unique, name_mr text);
create table if not exists chapters(id integer primary key, subject_id integer references subjects(id) on delete cascade, number integer, title_en text, title_mr text, unique(subject_id, number));
create table if not exists topics(id integer primary key, chapter_id integer references chapters(id) on delete cascade, ord integer, title_en text, title_mr text, questions text default '[]', scenes text default '{}', unique(chapter_id, title_en));
create table if not exists lessons(id integer primary key, topic_id integer references topics(id) on delete cascade, lang text, video text, subs text, note text, created text default current_timestamp);
create table if not exists progress(device text, topic_id integer, watched real default 0, score integer, primary key(device, topic_id));
"""

EXTRA = """
create table if not exists users(id integer primary key, email text unique, name text default '', grade text default '10', board text default 'Maharashtra SSC', lang text default 'en', created text default current_timestamp);
create table if not exists otps(email text primary key, code_hash text, expires real, attempts integer default 0, sent real);
create table if not exists subs(id integer primary key, user integer references users(id), plan text, valid_until real);
create table if not exists orders(id text primary key, user integer, plan text, amount integer, status text default 'pending');
create table if not exists user_progress(user integer, topic_id integer, watched real default 0, score integer, primary key(user, topic_id));
create table if not exists activity(user integer, day text, primary key(user, day));
"""

def db():
    c = sqlite3.connect(DATA / "app.db")
    c.row_factory = sqlite3.Row
    c.execute("pragma foreign_keys=on")
    return c

with db() as _c:
    _c.executescript(SCHEMA)
    _c.executescript(EXTRA)
    try: _c.execute("alter table topics add column scenes text default '{}'")
    except sqlite3.OperationalError: pass

def admin(x_admin_token: str = Header("")):
    if not secrets.compare_digest(x_admin_token, TOKEN):
        raise HTTPException(401, "Invalid admin token")

app = FastAPI(title="SSC Visual Learning API")

@app.get("/api/health")
def health():
    return {"ok": True}

@app.get("/api/tree")
def tree():
    c = db(); out = []
    for s in c.execute("select * from subjects order by id"):
        s = dict(s); s["chapters"] = []
        for ch in c.execute("select * from chapters where subject_id=? order by number", (s["id"],)):
            ch = dict(ch)
            ch["topics"] = [dict(t) for t in c.execute(
                "select t.id,t.ord,t.title_en,t.title_mr,(select group_concat(distinct lang) from lessons where topic_id=t.id) langs "
                "from topics t where chapter_id=? order by ord,id", (ch["id"],))]
            s["chapters"].append(ch)
        out.append(s)
    return out

@app.get("/api/legacy/topics/{tid}")
def topic(tid: int):
    c = db()
    t = c.execute("select * from topics where id=?", (tid,)).fetchone()
    if not t: raise HTTPException(404, "Topic not found")
    t = dict(t); t["questions"] = json.loads(t["questions"])
    t["lessons"] = [dict(r) for r in c.execute("select * from lessons where topic_id=? order by id", (tid,))]
    return t

class Manifest(BaseModel):
    subjects: list[dict]

@app.post("/api/import", dependencies=[Depends(admin)])
def import_manifest(m: Manifest):
    """Create or update subjects > chapters > topics (+ quiz questions) from one JSON manifest."""
    c = db(); n = {"subjects": 0, "chapters": 0, "topics": 0}
    for s in m.subjects:
        c.execute("insert into subjects(name_en,name_mr) values(?,?) on conflict(name_en) do update set name_mr=excluded.name_mr",
                  (s["name_en"], s.get("name_mr", s["name_en"])))
        sid = c.execute("select id from subjects where name_en=?", (s["name_en"],)).fetchone()[0]; n["subjects"] += 1
        for ch in s.get("chapters", []):
            c.execute("insert into chapters(subject_id,number,title_en,title_mr) values(?,?,?,?) on conflict(subject_id,number) do update set title_en=excluded.title_en,title_mr=excluded.title_mr",
                      (sid, ch["number"], ch["title_en"], ch.get("title_mr", ch["title_en"])))
            cid = c.execute("select id from chapters where subject_id=? and number=?", (sid, ch["number"])).fetchone()[0]; n["chapters"] += 1
            for i, tp in enumerate(ch.get("topics", []), 1):
                c.execute("insert into topics(chapter_id,ord,title_en,title_mr,questions,scenes) values(?,?,?,?,?,?) on conflict(chapter_id,title_en) do update set ord=excluded.ord,title_mr=excluded.title_mr,questions=excluded.questions,scenes=excluded.scenes",
                          (cid, i, tp["title_en"], tp.get("title_mr", tp["title_en"]), json.dumps(tp.get("questions", []), ensure_ascii=False), json.dumps(tp.get("scenes", {}), ensure_ascii=False)))
                n["topics"] += 1
    c.commit()
    return n

def save(f: UploadFile | None, allowed: set) -> str | None:
    if not f or not f.filename: return None
    ext = Path(f.filename).suffix.lower()
    if ext not in allowed: raise HTTPException(400, f"{f.filename}: allowed types {sorted(allowed)}")
    name = f"{uuid.uuid4().hex}{ext}"
    with open(MEDIA / name, "wb") as out:
        shutil.copyfileobj(f.file, out)
    if (MEDIA / name).stat().st_size > MAX_MB * 1024 * 1024:
        (MEDIA / name).unlink(); raise HTTPException(413, f"File larger than {MAX_MB} MB")
    return name

@app.post("/api/topics/{tid}/lessons", dependencies=[Depends(admin)])
def upload_lesson(tid: int, lang: str = Form(...), video: UploadFile = File(...),
                  subs: UploadFile | None = File(None), note: UploadFile | None = File(None)):
    if lang not in ("en", "mr"): raise HTTPException(400, "lang must be en or mr")
    c = db()
    if not c.execute("select 1 from topics where id=?", (tid,)).fetchone(): raise HTTPException(404, "Topic not found")
    v, s, n = save(video, VIDEO), save(subs, SUBS), save(note, NOTE)
    c.execute("delete from lessons where topic_id=? and lang=?", (tid, lang))  # one lesson per language; re-upload replaces
    c.execute("insert into lessons(topic_id,lang,video,subs,note) values(?,?,?,?,?)", (tid, lang, v, s, n)); c.commit()
    return {"ok": True, "video": f"/media/{v}"}

@app.delete("/api/lessons/{lid}", dependencies=[Depends(admin)])
def delete_lesson(lid: int):
    c = db(); c.execute("delete from lessons where id=?", (lid,)); c.commit(); return {"ok": True}

class Progress(BaseModel):
    device: str
    topic_id: int
    watched: float | None = None
    score: int | None = None

@app.post("/api/legacy/progress")
def progress(p: Progress):
    c = db()
    c.execute("insert into progress(device,topic_id,watched,score) values(?,?,?,?) on conflict(device,topic_id) do update set "
              "watched=coalesce(?,watched), score=coalesce(?,score)", (p.device, p.topic_id, p.watched or 0, p.score, p.watched, p.score))
    c.commit(); return {"ok": True}

@app.get("/api/legacy/progress/{device}")
def get_progress(device: str):
    return [dict(r) for r in db().execute("select topic_id,watched,score from progress where device=?", (device,))]

from .auth import router as _router
app.include_router(_router)
if not db().execute("select 1 from subjects").fetchone() and os.getenv("SEED_DEMO", "1") == "1":
    from .seed import load
    load()
app.mount("/media", StaticFiles(directory=MEDIA), name="media")
app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
