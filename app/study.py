"""Study features beyond lessons: board-pattern tests and past papers, flashcards with spaced revision,
the board exam countdown, refer-and-win, phone reminders (web push) and offline viewing licences.

Offline viewing: the app stores a lesson only inside its own private browser storage, encrypted with a key
that can't be exported, and plays it through the service worker. The licence handed out here says until when
the copy may be played (7 days, never past the membership for paid chapters); the app renews it when online.
"""
import os, re, json, time, uuid, shutil, secrets, threading, base64, urllib.parse
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Request
from pydantic import BaseModel
from .db import db, now, DATA
from .auth import student_any, student_req, premium_until, media_url, load_topic, public, GRADES
from .adminauth import admin

router = APIRouter(prefix="/api")
admin_router = APIRouter(prefix="/api/admin", dependencies=[Depends(admin)])
MEDIA = DATA / "media"
MEDIA.mkdir(parents=True, exist_ok=True)
PAPER = {".pdf", ".png", ".jpg", ".jpeg", ".webp"}
MAX_MB = int(os.getenv("MAX_UPLOAD_MB", "500"))
FRIEND_DAYS = int(os.getenv("REFERRAL_FRIEND_DAYS", "7"))     # a new student who joins with a code
REWARD_DAYS = int(os.getenv("REFERRAL_REWARD_DAYS", "30"))    # the student whose code it was, once the friend pays
OFFLINE_DAYS = 7
IST = timezone(timedelta(hours=5, minutes=30))

# ---------- small helpers ----------
def tx(v, n=600, lines=False) -> str:
    if lines:   # keep line breaks (answers written as points), at most one empty line in a row
        out = "\n".join(" ".join(l.split()) for l in str(v or "").strip().splitlines())
        while "\n\n\n" in out: out = out.replace("\n\n\n", "\n\n")
        return out.strip()[:n]
    return " ".join(str(v or "").split())[:n]

def get_setting(c, k: str):
    r = c.one("select v from settings where k=?", (k,))
    return r["v"] if r else None

def set_setting(c, k: str, v: str):
    c.run("insert into settings(k, v) values(?, ?) on conflict(k) do update set v=excluded.v", (k, v))

def is_member(c, s) -> bool:
    return premium_until(c, s["id"]) > time.time()

def chapter_free(c, chapter_id: int) -> bool:
    ch = c.one("select subject_id, number from chapters where id=?", (chapter_id,))
    return bool(ch) and ch["number"] == c.val("select min(number) m from chapters where subject_id=?", (ch["subject_id"],))

def grant_days(c, sid: int, days: int, plan: str):
    start = max(time.time(), premium_until(c, sid))
    c.run("insert into subs(student_id, plan, valid_until) values(?,?,?)", (sid, plan, start + days * 86400))

def bilingual(x, n=600, need=None, lines=False) -> dict:
    x = x or {}
    out = {"en": tx(x.get("en"), n, lines)}
    if tx(x.get("mr"), n): out["mr"] = tx(x.get("mr"), n, lines)
    if need and not out["en"]: raise HTTPException(400, need)
    return out

# ================= tests =================
def clean_questions(qs: list) -> list:
    """mcq: q, options {en: [4], mr?}, answer 0-3, model (explanation). written: q, model answer, self-marked."""
    out = []
    for i, x in enumerate(qs[:100], 1):
        kind = x.get("type") or "mcq"
        if kind not in ("mcq", "written"): raise HTTPException(400, f"Question {i}: type must be mcq or written")
        try: marks = float(x.get("marks") or 1)
        except (TypeError, ValueError): marks = 1
        item = {"type": kind, "section": tx(x.get("section"), 60), "marks": max(.5, min(marks, 10)),
                "q": bilingual(x.get("q"), need=f"Question {i}: write the question in English")}
        if kind == "mcq":
            o = x.get("options") or {}
            oe = [tx(v, 300) for v in (o.get("en") or [])]
            if len(oe) != 4 or not all(oe): raise HTTPException(400, f"Question {i}: fill in all 4 options in English")
            try: ans = int(x.get("answer"))
            except (TypeError, ValueError): ans = -1
            if ans not in range(4): raise HTTPException(400, f"Question {i}: choose the correct option")
            item["options"] = {"en": oe}
            om = [tx(v, 300) for v in (o.get("mr") or [])]
            if len(om) == 4 and all(om): item["options"]["mr"] = om
            item["answer"] = ans
            item["model"] = bilingual(x.get("model"), 1500, lines=True)
        else:
            item["model"] = bilingual(x.get("model"), 3000, need=f"Question {i}: write the model answer in English", lines=True)
        out.append(item)
    if not out: raise HTTPException(400, "Add at least one question")
    return out

def test_row_ok(c, t, s):
    if not t or not t["published"]: raise HTTPException(404, "Test not found")
    if t["grade"] != s["grade"]: raise HTTPException(403, f"This test is for Std {t['grade']} students")

def test_locked(c, t, s) -> bool:
    if t["free"] or is_member(c, s): return False
    return not (t["chapter_id"] and chapter_free(c, t["chapter_id"]))

def public_q(q: dict) -> dict:
    return {k: q[k] for k in ("type", "section", "marks", "q", "options") if k in q}

GRACE = 120   # seconds after the timer ends in which the final answers still count (slow networks)

def rank_of(c, test_id: int, sid: int):
    """Class rank on the test. Written answers are marked by students themselves, so ranks use only the
    multiple-choice questions, which the app checks (a test without any has no rank)."""
    qs = json.loads(c.val("select questions from tests where id=?", (test_id,)) or "[]")
    mcq = [(i, q) for i, q in enumerate(qs) if q["type"] == "mcq"]; top = sum(q["marks"] for _, q in mcq)
    if not top: return None
    best = {}
    for r in c.all("select student_id, answers from attempts where test_id=? and status in ('done','review')", (test_id,)):
        g = json.loads(r["answers"] or "[]")
        p = sum(q["marks"] for i, q in mcq if i < len(g) and g[i] == q["answer"]) / top
        best[r["student_id"]] = max(best.get(r["student_id"], 0), p)
    if sid not in best: return None
    return {"rank": 1 + sum(1 for v in best.values() if v > best[sid]), "of": len(best), "mcq": len(mcq) < len(qs)}

def attempt_view(c, a: dict, t: dict) -> dict:
    qs = json.loads(t["questions"]); ans = json.loads(a["answers"] or "[]"); marks = json.loads(a["marks"] or "[]")
    items = []
    for i, q in enumerate(qs):
        g = ans[i] if i < len(ans) else None
        it = {**public_q(q), "model": q.get("model") or {}, "given": g}
        if q["type"] == "mcq": it.update(answer=q["answer"], got=q["marks"] if g == q["answer"] else 0)
        else: it["got"] = marks[i] if i < len(marks) else None
        items.append(it)
    out = {"id": a["id"], "test_id": t["id"], "title_en": t["title_en"], "title_mr": t["title_mr"], "status": a["status"],
           "score": a["score"], "max": a["max_score"], "items": items, "started": a["started"], "finished": a["finished"]}
    if a["status"] == "done": out["rank"] = rank_of(c, t["id"], a["student_id"])
    return out

@router.get("/tests")
def list_tests(s=Depends(student_req)):
    with db() as c:
        member = is_member(c, s)
        free_ch = {r["id"] for r in c.all("select ch.id from chapters ch where ch.number=(select min(number) from chapters x where x.subject_id=ch.subject_id)")}
        rows = c.all("select t.*, su.name_en sn, su.name_mr sm, ch.number cn, ch.title_en cte, ch.title_mr ctm from tests t join subjects su on su.id=t.subject_id "
                     "left join chapters ch on ch.id=t.chapter_id where t.grade=? and t.published=1 order by su.id, ch.number, t.id", (s["grade"],))
        mine = {}
        for a in c.all("select a.test_id, a.score, a.max_score, a.status, a.id from attempts a join tests t on t.id=a.test_id where a.student_id=? and t.grade=? order by a.id", (s["id"], s["grade"])):
            m = mine.setdefault(a["test_id"], {"best": None, "n": 0, "last": None, "open": None})
            if a["status"] == "done":
                p = round(100 * (a["score"] or 0) / (a["max_score"] or 1)); m["best"] = max(m["best"] or 0, p); m["n"] += 1; m["last"] = a["id"]
            elif a["status"] == "review": m["last"] = a["id"]
        tests = []
        for t in rows:
            qs = json.loads(t["questions"] or "[]")
            locked = not (t["free"] or member or (t["chapter_id"] in free_ch))
            tests.append({"id": t["id"], "subject_id": t["subject_id"], "subject_en": t["sn"], "subject_mr": t["sm"], "chapter": t["cn"],
                          "chapter_en": t["cte"], "chapter_mr": t["ctm"], "kind": "chapter" if t["chapter_id"] else "mock",
                          "title_en": t["title_en"], "title_mr": t["title_mr"], "minutes": t["minutes"], "n": len(qs),
                          "marks": sum(q["marks"] for q in qs), "written": sum(1 for q in qs if q["type"] == "written"),
                          "locked": locked, "free": bool(t["free"]), "me": mine.get(t["id"])})
        papers = []
        for p in c.all("select p.*, su.name_en sn, su.name_mr sm from papers p join subjects su on su.id=p.subject_id where p.grade=? order by su.id, p.year desc, p.id desc", (s["grade"],)):
            locked = not (p["free"] or member)
            papers.append({"id": p["id"], "subject_id": p["subject_id"], "subject_en": p["sn"], "subject_mr": p["sm"], "year": p["year"],
                           "title_en": p["title_en"], "title_mr": p["title_mr"], "locked": locked, "free": bool(p["free"]),
                           "file_url": None if locked else media_url(p["file"]), "solution_url": None if locked else media_url(p["solution"])})
    return {"tests": tests, "papers": papers}

@router.post("/tests/{tid}/start")
def start_test(tid: int, s=Depends(student_req)):
    with db() as c:
        t = c.one("select * from tests where id=?", (tid,)); test_row_ok(c, t, s)
        if test_locked(c, t, s): raise HTTPException(403, "This test is part of the membership")
        qs = json.loads(t["questions"])
        a = c.one("select * from attempts where test_id=? and student_id=? and status='open' order by id desc", (tid, s["id"]))
        if a and a["started"] + t["minutes"] * 60 + 300 < time.time():   # an old unfinished attempt: submit what was saved
            c.run("update attempts set status='abandoned' where id=?", (a["id"],)); a = None
        if not a:
            aid = c.val("insert into attempts(test_id, student_id, answers, marks, score, max_score, status, started) values(?,?,?,?,?,?,?,?) returning id",
                        (tid, s["id"], "[]", "[]", 0, sum(q["marks"] for q in qs), "open", now()))
            a = c.one("select * from attempts where id=?", (aid,))
        return {"attempt": a["id"], "started": a["started"], "deadline": a["started"] + t["minutes"] * 60, "now": time.time(),
                "test": {"id": t["id"], "title_en": t["title_en"], "title_mr": t["title_mr"], "minutes": t["minutes"],
                         "questions": [public_q(q) for q in qs]}, "answers": json.loads(a["answers"] or "[]")}

class SubmitIn(BaseModel): answers: list; final: bool = True
class MarksIn(BaseModel): marks: dict   # question index -> marks the student gave themselves

def _own_attempt(c, aid: int, s):
    a = c.one("select * from attempts where id=?", (aid,))
    if not a or a["student_id"] != s["id"]: raise HTTPException(404, "Attempt not found")
    return a, c.one("select * from tests where id=?", (a["test_id"],))

@router.post("/attempts/{aid}/submit")
def submit_test(aid: int, b: SubmitIn, s=Depends(student_req)):
    with db() as c:
        a, t = _own_attempt(c, aid, s)
        if a["status"] != "open": raise HTTPException(400, "This test was already submitted")
        qs = json.loads(t["questions"]); given = []
        late = time.time() > a["started"] + t["minutes"] * 60 + GRACE
        if late and not b.final: raise HTTPException(400, "Time is up for this test")
        sent = json.loads(a["answers"] or "[]") if late else b.answers   # after time is up, only answers saved in time count
        for i, q in enumerate(qs):
            g = sent[i] if i < len(sent) else None
            if q["type"] == "mcq": given.append(g if isinstance(g, int) and 0 <= g < 4 else None)
            else: given.append(str(g or "")[:4000] or None)
        if not b.final:   # autosave while the test is going on
            c.run("update attempts set answers=? where id=?", (json.dumps(given, ensure_ascii=False), aid)); return {"ok": True}
        auto = sum(q["marks"] for q, g in zip(qs, given) if q["type"] == "mcq" and g == q["answer"])
        written = any(q["type"] == "written" for q in qs)
        c.run("update attempts set answers=?, score=?, status=?, finished=? where id=?",
              (json.dumps(given, ensure_ascii=False), auto, "review" if written else "done", now(), aid))
        return attempt_view(c, c.one("select * from attempts where id=?", (aid,)), t)

@router.post("/attempts/{aid}/marks")
def self_mark(aid: int, b: MarksIn, s=Depends(student_req)):
    """Written answers are checked by the student against the model answer (like checking with a teacher's key)."""
    with db() as c:
        a, t = _own_attempt(c, aid, s)
        if a["status"] != "review": raise HTTPException(400, "This test has no answers waiting to be checked")
        qs = json.loads(t["questions"]); given = json.loads(a["answers"] or "[]"); marks = [None] * len(qs); total = 0
        for i, q in enumerate(qs):
            if q["type"] == "mcq":
                total += q["marks"] if i < len(given) and given[i] == q["answer"] else 0; continue
            try: m = float(b.marks.get(str(i), 0))
            except (TypeError, ValueError): m = 0
            m = 0 if not (i < len(given) and given[i]) else max(0, min(q["marks"], round(m * 2) / 2))   # blank answers get 0
            marks[i] = m; total += m
        c.run("update attempts set marks=?, score=?, status='done' where id=?", (json.dumps(marks), total, aid))
        return attempt_view(c, c.one("select * from attempts where id=?", (aid,)), t)

@router.get("/attempts/{aid}")
def get_attempt(aid: int, s=Depends(student_req)):
    with db() as c:
        a, t = _own_attempt(c, aid, s)
        if a["status"] == "open": raise HTTPException(400, "Finish the test first")
        return attempt_view(c, a, t)

# admin: tests and papers
class TestIn(BaseModel):
    grade: str; subject_id: int; chapter_id: int | None = None; title_en: str; title_mr: str = ""
    minutes: int = 30; free: bool = False; published: bool = False; questions: list[dict] = []

def _test_values(c, b: TestIn):
    if b.grade not in GRADES: raise HTTPException(400, "Choose Std 8, 9 or 10")
    su = c.one("select grade from subjects where id=?", (b.subject_id,))
    if not su or su["grade"] != b.grade: raise HTTPException(400, "Choose a subject of this class")
    if b.chapter_id and not c.one("select 1 x from chapters where id=? and subject_id=?", (b.chapter_id, b.subject_id)):
        raise HTTPException(400, "That chapter isn't part of this subject")
    title = tx(b.title_en, 160)
    if not title: raise HTTPException(400, "Enter the test name")
    return (b.grade, b.subject_id, b.chapter_id or None, title, tx(b.title_mr, 160) or title, max(5, min(b.minutes, 240)),
            json.dumps(clean_questions(b.questions), ensure_ascii=False), int(b.free), int(b.published))

@admin_router.get("/tests")
def admin_tests(grade: str = "10"):
    with db() as c:
        subs = c.all("select id, name_en from subjects where grade=? order by id", (grade,))
        for x in subs: x["chapters"] = c.all("select id, number, title_en from chapters where subject_id=? order by number", (x["id"],))
        tests = c.all("select t.*, (select count(*) from attempts a where a.test_id=t.id and a.status='done') done from tests t where t.grade=? order by t.subject_id, t.id", (grade,))
        for t in tests: t["questions"] = json.loads(t["questions"] or "[]"); t["free"] = bool(t["free"]); t["published"] = bool(t["published"])
        papers = c.all("select * from papers where grade=? order by subject_id, year desc", (grade,))
        for p in papers: p["file_url"] = media_url(p["file"]); p["solution_url"] = media_url(p["solution"]); p["free"] = bool(p["free"])
        exam = get_setting(c, f"exam:{grade}")
    return {"grade": grade, "subjects": subs, "tests": tests, "papers": papers, "exam": json.loads(exam) if exam else None}

@admin_router.post("/tests")
def add_test(b: TestIn):
    with db() as c:
        v = _test_values(c, b)
        return {"id": c.val("insert into tests(grade, subject_id, chapter_id, title_en, title_mr, minutes, questions, free, published, created) "
                            "values(?,?,?,?,?,?,?,?,?,?) returning id", (*v, now()))}

@admin_router.put("/tests/{tid}")
def edit_test(tid: int, b: TestIn):
    with db() as c:
        if not c.one("select 1 x from tests where id=?", (tid,)): raise HTTPException(404, "Test not found")
        v = _test_values(c, b)
        c.run("update tests set grade=?, subject_id=?, chapter_id=?, title_en=?, title_mr=?, minutes=?, questions=?, free=?, published=? where id=?", (*v, tid))
    return {"ok": True}

@admin_router.delete("/tests/{tid}")
def delete_test(tid: int):
    with db() as c:
        if not c.run("delete from tests where id=?", (tid,)).rowcount: raise HTTPException(404, "Test not found")
    return {"ok": True}

def _save_file(f: UploadFile | None) -> str | None:
    if not f or not f.filename: return None
    ext = Path(f.filename).suffix.lower()
    if ext not in PAPER: raise HTTPException(400, f"{f.filename}: upload a PDF or an image")
    name = f"{uuid.uuid4().hex}{ext}"
    with open(MEDIA / name, "wb") as out: shutil.copyfileobj(f.file, out)
    if (MEDIA / name).stat().st_size > MAX_MB * 1024 * 1024:
        (MEDIA / name).unlink(); raise HTTPException(413, f"File larger than {MAX_MB} MB")
    return name

@admin_router.post("/papers")
def add_paper(grade: str = Form(...), subject_id: int = Form(...), year: int = Form(...), title_en: str = Form(...), title_mr: str = Form(""),
              free: bool = Form(False), file: UploadFile = File(...), solution: UploadFile | None = File(None)):
    if grade not in GRADES: raise HTTPException(400, "Choose Std 8, 9 or 10")
    if not 1990 <= year <= 2100: raise HTTPException(400, "Enter the year of the paper")
    with db() as c:
        su = c.one("select grade from subjects where id=?", (subject_id,))
        if not su or su["grade"] != grade: raise HTTPException(400, "Choose a subject of this class")
    title = tx(title_en, 160)
    if not title: raise HTTPException(400, "Enter the paper's name")
    f, sol = _save_file(file), _save_file(solution)
    if not f: raise HTTPException(400, "Choose the question paper file")
    with db() as c:
        pid = c.val("insert into papers(grade, subject_id, year, title_en, title_mr, file, solution, free, created) values(?,?,?,?,?,?,?,?,?) returning id",
                    (grade, subject_id, year, title, tx(title_mr, 160) or title, f, sol, int(free), now()))
    return {"id": pid}

@admin_router.delete("/papers/{pid}")
def delete_paper(pid: int):
    with db() as c:
        p = c.one("select file, solution from papers where id=?", (pid,))
        if not p: raise HTTPException(404, "Paper not found")
        c.run("delete from papers where id=?", (pid,))
    for k in ("file", "solution"):
        if p[k] and re.match(r"^[0-9a-f]{32}\.[a-z0-9]{2,5}$", p[k]): (MEDIA / p[k]).unlink(missing_ok=True)
    return {"ok": True}

# ================= flashcards =================
BOX_DAYS = {1: 1, 2: 3, 3: 7, 4: 16, 5: 35}   # Leitner boxes: a card you know comes back less and less often

class CardsIn(BaseModel): cards: list[dict]

@admin_router.put("/topics/{tid}/cards")
def save_cards(tid: int, b: CardsIn):
    out, seen = [], set()
    for i, x in enumerate(b.cards[:80], 1):
        cid = re.sub(r"[^a-z0-9]", "", str(x.get("id") or ""))[:12] or secrets.token_hex(4)
        while cid in seen: cid = secrets.token_hex(4)
        seen.add(cid)
        out.append({"id": cid, "f": bilingual(x.get("f"), 300, need=f"Card {i}: write the front in English"),
                    "b": bilingual(x.get("b"), 800, need=f"Card {i}: write the back in English", lines=True)})
    with db() as c:
        if not c.run("update topics set cards=? where id=?", (json.dumps(out, ensure_ascii=False), tid)).rowcount:
            raise HTTPException(404, "Topic not found")
    return {"ok": True, "cards": len(out)}

@router.get("/cards/topic/{tid}")
def topic_cards(tid: int, s=Depends(student_req)):
    with db() as c:
        t = load_topic(c, tid, s)
        if t["locked"]: raise HTTPException(403, "This chapter is part of the membership")
        cards = json.loads(c.val("select cards from topics where id=?", (tid,)) or "[]")
        prog = {r["card"]: {"box": r["box"], "due": r["due"]} for r in c.all("select card, box, due from card_progress where student_id=? and topic_id=?", (s["id"], tid))}
    return {"id": tid, "title_en": t["title_en"], "title_mr": t["title_mr"], "cards": cards, "progress": prog}

def _open_topics(c, s):
    """Topics of the student's class that they can open, with their flashcards."""
    rows = c.all("select t.id, t.title_en, t.title_mr, t.cards, ch.id cid, ch.number cn, ch.subject_id sid from topics t join chapters ch on ch.id=t.chapter_id "
                 "join subjects su on su.id=ch.subject_id where su.grade=? and t.cards is not null and t.cards <> '[]'", (s["grade"],))
    member = is_member(c, s); firsts = {}
    for r in c.all("select subject_id, min(number) m from chapters group by subject_id"): firsts[r["subject_id"]] = r["m"]
    return [r for r in rows if member or r["cn"] == firsts.get(r["sid"])]

def due_cards(c, s, limit=40) -> dict:
    t0 = time.time(); topics = _open_topics(c, s)
    prog = {(r["topic_id"], r["card"]): r for r in c.all("select topic_id, card, box, due from card_progress where student_id=?", (s["id"],))}
    watched = {r["topic_id"] for r in c.all("select topic_id from progress where student_id=? and watched >= 0.5", (s["id"],))}
    due, new = [], []
    for t in topics:
        for card in json.loads(t["cards"] or "[]"):
            p = prog.get((t["id"], card["id"]))
            item = {"topic_id": t["id"], "title_en": t["title_en"], "title_mr": t["title_mr"], "card": card}
            if p and (p["due"] or 0) <= t0: due.append((p["due"] or 0, item))
            elif not p and t["id"] in watched: new.append(item)   # cards of lessons already watched, never revised yet
    due.sort(key=lambda x: x[0])
    items = [x for _, x in due][:limit]; items += new[:max(0, min(15, limit - len(items)))]
    return {"n_due": len(due), "n_new": len(new), "items": items}

@router.get("/cards/due")
def cards_due(s=Depends(student_req)):
    with db() as c: return due_cards(c, s)

class ReviewIn(BaseModel): topic_id: int; card: str; ok: bool

@router.post("/cards/review")
def review_card(b: ReviewIn, s=Depends(student_req)):
    with db() as c:
        t = load_topic(c, b.topic_id, s)
        if t["locked"]: raise HTTPException(403, "This chapter is part of the membership")
        old = c.one("select box from card_progress where student_id=? and topic_id=? and card=?", (s["id"], b.topic_id, b.card[:12]))
        box = min((old["box"] if old else 0) + 1, 5) if b.ok else 0
        due = time.time() + (BOX_DAYS[box] * 86400 if box else 600)   # a missed card comes back in 10 minutes
        c.run("insert into card_progress(student_id, topic_id, card, box, due) values(?,?,?,?,?) "
              "on conflict(student_id, topic_id, card) do update set box=excluded.box, due=excluded.due", (s["id"], b.topic_id, b.card[:12], box, due))
    return {"box": box, "due": due}

# ================= exam countdown, summary for the home page =================
class ExamIn(BaseModel): grade: str; date: str = ""; label_en: str = ""; label_mr: str = ""

@admin_router.put("/exam")
def set_exam(b: ExamIn):
    if b.grade not in GRADES: raise HTTPException(400, "Choose Std 8, 9 or 10")
    with db() as c:
        if not b.date:
            c.run("delete from settings where k=?", (f"exam:{b.grade}",)); return {"ok": True, "exam": None}
        try: date.fromisoformat(b.date)
        except ValueError: raise HTTPException(400, "Enter the exam date")
        e = {"date": b.date, "label_en": tx(b.label_en, 80) or ("SSC board exam" if b.grade == "10" else "Annual exam"),
             "label_mr": tx(b.label_mr, 80) or ("SSC बोर्ड परीक्षा" if b.grade == "10" else "वार्षिक परीक्षा")}
        set_setting(c, f"exam:{b.grade}", json.dumps(e, ensure_ascii=False))
    return {"ok": True, "exam": e}

def exam_for(c, grade: str):
    v = get_setting(c, f"exam:{grade}")
    if not v: return None
    e = json.loads(v); left = (date.fromisoformat(e["date"]) - datetime.now(IST).date()).days
    return {**e, "days": left} if left >= 0 else None

@router.get("/study/summary")
def summary(s=Depends(student_req)):
    with db() as c:
        d = due_cards(c, s, limit=0)
        n_tests = c.val("select count(*) n from tests where grade=? and published=1", (s["grade"],))
        return {"exam": exam_for(c, s["grade"]), "cards_due": d["n_due"], "cards_new": d["n_new"], "tests": n_tests}

# ================= refer and win =================
CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

def ref_code(c, s) -> str:
    if s.get("ref_code"): return s["ref_code"]
    for _ in range(20):
        code = "".join(secrets.choice(CODE_CHARS) for _ in range(6))
        if not c.one("select 1 x from students where ref_code=?", (code,)):
            c.run("update students set ref_code=? where id=? and ref_code is null", (code, s["id"]))
            return c.val("select ref_code from students where id=?", (s["id"],))
    raise HTTPException(500, "Couldn't make a referral code. Try again.")

def find_referrer(c, code: str) -> int | None:
    """The student whose invite code a new student typed at sign-up (None if they left it empty)."""
    code = re.sub(r"[^A-Z0-9]", "", (code or "").upper())[:12]
    if not code: return None
    r = c.one("select id from students where ref_code=?", (code,))
    if not r: raise HTTPException(400, "That invite code doesn't exist. Check it, or leave it empty.")
    return r["id"]

def reward_referral(c, sid: int):
    """After an invited student's first payment, both get free membership days, once. Rewards wait for a real
    payment so that making fake accounts earns nothing."""
    s = c.one("select referred_by, ref_paid from students where id=?", (sid,))
    if s and s["referred_by"] and not s["ref_paid"]:
        c.run("update students set ref_paid=1 where id=?", (sid,))
        grant_days(c, sid, FRIEND_DAYS, "referral")
        grant_days(c, s["referred_by"], REWARD_DAYS, "referral")
        send_push_bg(s["referred_by"], {"en": "You earned free membership! 🎉", "mr": "तुम्हाला मोफत सदस्यत्व मिळाले! 🎉"},
                     {"en": f"A friend you invited joined. {REWARD_DAYS} days have been added to your membership.",
                      "mr": f"तुम्ही बोलावलेला मित्र सदस्य झाला. तुमच्या सदस्यत्वात {REWARD_DAYS} दिवस जोडले."}, "/#/refer")

@router.get("/refer")
def refer(s=Depends(student_req)):
    with db() as c:
        code = ref_code(c, s)
        joined = c.val("select count(*) n from students where referred_by=?", (s["id"],))
        paid = c.val("select count(*) n from students where referred_by=? and ref_paid=1", (s["id"],))
    return {"code": code, "joined": joined, "paid": paid, "days": paid * REWARD_DAYS, "friend_days": FRIEND_DAYS, "reward_days": REWARD_DAYS}

# ================= reminders (web push) =================
def _vapid_keys(c):
    priv = get_setting(c, "vapid_private")
    if not priv:
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives import serialization
        k = ec.generate_private_key(ec.SECP256R1())
        b64 = lambda x: base64.urlsafe_b64encode(x).decode().rstrip("=")
        c.run("insert into settings(k, v) values('vapid_private', ?) on conflict(k) do nothing", (b64(k.private_numbers().private_value.to_bytes(32, "big")),))
        c.run("insert into settings(k, v) values('vapid_public', ?) on conflict(k) do nothing",
              (b64(k.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)),))
    return get_setting(c, "vapid_private"), get_setting(c, "vapid_public")

@router.get("/push/key")
def push_key(s=Depends(student_req)):
    with db() as c: return {"key": _vapid_keys(c)[1]}

class SubIn(BaseModel): endpoint: str; keys: dict
PUSH_HOSTS = ("fcm.googleapis.com", "updates.push.services.mozilla.com", ".push.apple.com", ".notify.windows.com")
PUSH_DEVICES = 5

def push_ok(url: str) -> bool:
    """Only the browsers' own push services, so the server never sends requests anywhere else."""
    try: u = urllib.parse.urlsplit(url); port = u.port
    except ValueError: return False
    h = (u.hostname or "").lower()
    return (u.scheme == "https" and port in (None, 443) and not u.username and not u.password and len(url) <= 1000
            and any(h.endswith(x) if x.startswith(".") else h == x for x in PUSH_HOSTS))

@router.post("/push/subscribe")
def push_subscribe(b: SubIn, request: Request, s=Depends(student_req)):
    if not push_ok(b.endpoint): raise HTTPException(400, "Invalid subscription")
    with db() as c:
        c.run("insert into push_subs(student_id, endpoint, p256dh, auth, created) values(?,?,?,?,?) on conflict(endpoint) "
              "do update set student_id=excluded.student_id, p256dh=excluded.p256dh, auth=excluded.auth",
              (s["id"], b.endpoint, str(b.keys.get("p256dh", ""))[:200], str(b.keys.get("auth", ""))[:100], now()))
        c.run("delete from push_subs where student_id=? and endpoint not in "   # keep the newest few devices
              "(select endpoint from push_subs where student_id=? order by created desc limit ?)", (s["id"], s["id"], PUSH_DEVICES))
        origin = str(request.base_url).rstrip("/")
        if origin.startswith("https://") and not get_setting(c, "push_sub"): set_setting(c, "push_sub", origin)
        c.run("update students set remind=1 where id=?", (s["id"],))
    return {"ok": True}

class UnsubIn(BaseModel): endpoint: str

@router.post("/push/unsubscribe")
def push_unsubscribe(b: UnsubIn, s=Depends(student_any)):
    with db() as c: c.run("delete from push_subs where endpoint=? and student_id=?", (b.endpoint, s["id"]))
    return {"ok": True}

class RemindIn(BaseModel): remind: bool; hour: int = 19

@router.put("/me/reminders")
def set_reminders(b: RemindIn, s=Depends(student_req)):
    if not 5 <= b.hour <= 22: raise HTTPException(400, "Choose a time between 5 am and 10 pm")
    with db() as c:
        c.run("update students set remind=?, remind_hour=? where id=?", (int(b.remind), b.hour, s["id"]))
        return public(c, c.one("select * from students where id=?", (s["id"],)))

def send_push(sid: int, title: dict, body: dict, url: str = "/#/home", tag: str = "conceptlab", count: int | None = None):
    """Send to every device the student turned reminders on. Expired subscriptions are removed."""
    try:
        from pywebpush import webpush, WebPushException
        from py_vapid import Vapid02
    except ImportError:
        return 0
    with db() as c:
        subs = [x for x in c.all("select endpoint, p256dh, auth from push_subs where student_id=?", (sid,)) if push_ok(x["endpoint"])]
        if not subs: return 0
        priv, _ = _vapid_keys(c); claim = get_setting(c, "push_sub") or "mailto:noreply@conceptlab.app"
        lang = c.val("select lang from students where id=?", (sid,)) or "en"
    v = Vapid02.from_raw(priv.encode()); sent = 0
    data = json.dumps({"title": title.get(lang) or title["en"], "body": body.get(lang) or body["en"], "url": url, "tag": tag, "count": count}, ensure_ascii=False)
    for x in subs:
        try:
            webpush({"endpoint": x["endpoint"], "keys": {"p256dh": x["p256dh"], "auth": x["auth"]}}, data,
                    vapid_private_key=v, vapid_claims={"sub": claim}, ttl=12 * 3600, timeout=10); sent += 1
        except WebPushException as e:
            if e.response is not None and e.response.status_code in (404, 410):
                with db() as c: c.run("delete from push_subs where endpoint=?", (x["endpoint"],))
        except Exception:
            pass
    return sent

def send_push_bg(sid: int, title: dict, body: dict, url: str = "/#/home"):
    threading.Thread(target=send_push, args=(sid, title, body, url), daemon=True).start()

def run_reminders(at: datetime | None = None) -> int:
    """Every scheduled notification (daily reminder, streak alert, weekly summary, exam countdown, new content)."""
    from .notify import run_scheduled
    return run_scheduled(at)

@admin_router.post("/remind")
def remind_now():
    """Called every hour by a scheduled job (and by the server itself while it's awake)."""
    return {"sent": run_reminders()}

def start_reminders():
    if os.getenv("REMINDERS", "1") != "1": return
    def loop():
        while True:
            time.sleep(600)
            try: run_reminders()
            except Exception as e: print("[reminders]", e)
    threading.Thread(target=loop, daemon=True).start()

# ================= offline viewing licence =================
def _licence(c, tid: int, s):
    t = load_topic(c, tid, s)
    if t["locked"]: raise HTTPException(403, "This chapter is part of the membership")
    exp = time.time() + OFFLINE_DAYS * 86400
    ch = c.val("select chapter_id from topics where id=?", (tid,))
    if not chapter_free(c, ch): exp = min(exp, premium_until(c, s["id"]))
    return t, exp

@router.get("/offline/{tid}")
def offline_licence(tid: int, s=Depends(student_req)):
    with db() as c:
        t, exp = _licence(c, tid, s)
        files = []
        for l in t.get("lessons", []):
            k = "" if l["lang"] == "all" else "_" + l["lang"]
            for f, u in (("v", l["video_url"]), ("a", l["audio_url"]), ("s", l["subs_url"])):
                if u and not u.startswith("vdo:"): files.append({"k": f + k, "url": u})
        if any((l["video_url"] or "").startswith("vdo:") for l in t.get("lessons", [])):
            raise HTTPException(400, "Protected videos can't be saved for offline viewing")
        if not any(f["k"].startswith("v") for f in files): raise HTTPException(400, "This lesson has no video to save")
    return {"id": tid, "title_en": t["title_en"], "title_mr": t["title_mr"], "exp": exp, "uid": s["id"], "files": files}

class CheckIn(BaseModel): ids: list[int]

@router.post("/offline/check")
def offline_check(b: CheckIn, s=Depends(student_req)):
    """Renew the licences of saved lessons; lessons the student can no longer open must be deleted."""
    ok, gone = {}, []
    with db() as c:
        for tid in b.ids[:50]:
            try: ok[str(tid)] = _licence(c, tid, s)[1]
            except HTTPException: gone.append(tid)
    return {"ok": ok, "gone": gone}
