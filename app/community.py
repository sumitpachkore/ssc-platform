"""Community: students post doubts, and other students or verified teachers answer them.

- A student sees and posts doubts for their own class only (each class has its own syllabus).
- Verified teachers (students.role = 'teacher', set by the admin) can read and answer doubts of every class;
  their answers carry a "Verified teacher" badge and are listed first.
- Authors can delete their own doubts and answers, and the doubt's author can mark one answer as the best.
- The admin can read and delete everything (see the /api/admin/community routes in main.py).
"""
import time
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from .db import db, now
from .auth import student_req, GRADES

router = APIRouter(prefix="/api/community")
PER_PAGE = 20
DAY_LIMITS = {"doubts": 10, "answers": 40}   # per account per 24 hours, to keep spam down


def is_teacher(s) -> bool:
    return (s.get("role") or "student") == "teacher"

def display_name(name: str, role: str | None) -> str:
    """Students are shown as first name and last initial ("Asha P."); teachers by full name."""
    if role == "teacher": return name
    parts = name.split()
    return parts[0] + (f" {parts[-1][0]}." if len(parts) > 1 else "")

def _clean(text: str, lo: int, hi: int, what: str) -> str:
    text = "\n".join(" ".join(line.split()) for line in (text or "").strip().splitlines()).strip()
    while "\n\n\n" in text: text = text.replace("\n\n\n", "\n\n")
    if not lo <= len(text) <= hi: raise HTTPException(400, f"{what} must be {lo} to {hi} characters")
    return text

def _limit(c, table: str, sid: int):
    n = c.val(f"select count(*) n from {table} where student_id=? and created >= ?", (sid, time.time() - 86400))
    if n >= DAY_LIMITS[table]:
        raise HTTPException(429, "You've posted a lot today. Please try again tomorrow.")

def _grade_for(s, grade: str | None) -> str:
    if is_teacher(s) and grade in GRADES: return grade
    return s["grade"]

def _doubt(c, did: int, s) -> dict:
    d = c.one("select * from doubts where id=?", (did,))
    if not d: raise HTTPException(404, "This doubt was removed")
    if d["grade"] != s["grade"] and not is_teacher(s): raise HTTPException(403, f"This doubt is for Std {d['grade']} students")
    return d

LIST_SQL = ("select d.id, d.title, d.body, d.created, d.grade, d.subject_id, d.best_answer, d.student_id, "
            "su.name_en subject_en, su.name_mr subject_mr, st.name author, st.role author_role, "
            "(select count(*) from answers a where a.doubt_id=d.id) answers, "
            "(select count(*) from answers a join students t on t.id=a.student_id where a.doubt_id=d.id and t.role='teacher') teacher_answers "
            "from doubts d join students st on st.id=d.student_id left join subjects su on su.id=d.subject_id")


def _public_doubt(r: dict, s, full=False) -> dict:
    body = r["body"] or ""
    return {"id": r["id"], "title": r["title"], "body": body if full else body[:220] + ("…" if len(body) > 220 else ""),
            "created": r["created"], "grade": r["grade"], "subject_id": r["subject_id"],
            "subject_en": r["subject_en"], "subject_mr": r["subject_mr"], "answers": r["answers"],
            "teacher_answers": r["teacher_answers"], "solved": bool(r["best_answer"]), "best_answer": r["best_answer"],
            "author": display_name(r["author"], r["author_role"]), "author_teacher": r["author_role"] == "teacher",
            "mine": r["student_id"] == s["id"]}


@router.get("")
def list_doubts(filter: str = "all", subject: int = 0, q: str = "", grade: str = "", page: int = 1, s=Depends(student_req)):
    g = _grade_for(s, grade); page = max(page, 1)
    where, args = ["d.grade = ?"], [g]
    if subject: where.append("d.subject_id = ?"); args.append(subject)
    if filter == "unanswered": where.append("not exists (select 1 from answers a where a.doubt_id=d.id)")
    elif filter == "mine": where.append("d.student_id = ?"); args.append(s["id"])
    if q.strip():
        where.append("(lower(d.title) like ? or lower(d.body) like ?)"); like = f"%{q.strip().lower()[:80]}%"; args += [like, like]
    w = " where " + " and ".join(where)
    with db() as c:
        total = c.val(f"select count(*) n from doubts d{w}", args)
        rows = c.all(f"{LIST_SQL}{w} order by d.created desc limit ? offset ?", (*args, PER_PAGE, (page - 1) * PER_PAGE))
        subjects = c.all("select id, name_en, name_mr from subjects where grade=? order by id", (g,))
    return {"grade": g, "total": total, "page": page, "per": PER_PAGE, "subjects": subjects,
            "teacher": is_teacher(s), "rows": [_public_doubt(r, s) for r in rows]}


class DoubtIn(BaseModel): title: str; body: str = ""; subject_id: int | None = None; grade: str | None = None

@router.post("")
def ask(b: DoubtIn, s=Depends(student_req)):
    title, body = _clean(b.title, 8, 150, "Your question"), _clean(b.body, 0, 2000, "The details")
    g = _grade_for(s, b.grade)
    with db() as c:
        _limit(c, "doubts", s["id"])
        if b.subject_id and not c.one("select 1 x from subjects where id=? and grade=?", (b.subject_id, g)):
            raise HTTPException(400, "Choose one of your class's subjects")
        did = c.val("insert into doubts(student_id, grade, subject_id, title, body, created) values(?,?,?,?,?,?) returning id",
                    (s["id"], g, b.subject_id or None, title, body, now()))
    return {"id": did}


@router.get("/{did}")
def read_doubt(did: int, s=Depends(student_req)):
    with db() as c:
        _doubt(c, did, s)
        r = c.one(f"{LIST_SQL} where d.id=?", (did,))
        ans = c.all("select a.id, a.body, a.created, a.student_id, st.name, st.role from answers a join students st on st.id=a.student_id "
                    "where a.doubt_id=? order by a.created", (did,))
    best = r["best_answer"]
    out = [{"id": a["id"], "body": a["body"], "created": a["created"], "author": display_name(a["name"], a["role"]),
            "teacher": a["role"] == "teacher", "mine": a["student_id"] == s["id"], "best": a["id"] == best} for a in ans]
    out.sort(key=lambda a: (not a["best"], not a["teacher"], a["created"]))   # best answer, then teachers, then oldest first
    return {**_public_doubt(r, s, full=True), "answer_list": out}


class AnswerIn(BaseModel): body: str

@router.post("/{did}/answers")
def answer(did: int, b: AnswerIn, s=Depends(student_req)):
    body = _clean(b.body, 2, 3000, "Your answer")
    with db() as c:
        d = _doubt(c, did, s)
        if d["student_id"] == s["id"]: raise HTTPException(403, "You can't answer your own doubt")
        _limit(c, "answers", s["id"])
        aid = c.val("insert into answers(doubt_id, student_id, body, created) values(?,?,?,?) returning id", (did, s["id"], body, now()))
    return {"id": aid}


class BestIn(BaseModel): answer_id: int | None = None

@router.post("/{did}/best")
def mark_best(did: int, b: BestIn, s=Depends(student_req)):
    with db() as c:
        d = _doubt(c, did, s)
        if d["student_id"] != s["id"]: raise HTTPException(403, "Only the person who asked can choose the best answer")
        if b.answer_id and not c.one("select 1 x from answers where id=? and doubt_id=?", (b.answer_id, did)):
            raise HTTPException(404, "Answer not found")
        c.run("update doubts set best_answer=? where id=?", (b.answer_id, did))
    return {"ok": True}


@router.delete("/{did}")
def delete_doubt(did: int, s=Depends(student_req)):
    with db() as c:
        d = c.one("select student_id from doubts where id=?", (did,))
        if not d: raise HTTPException(404, "This doubt was removed")
        if d["student_id"] != s["id"]: raise HTTPException(403, "You can only delete your own doubts")
        c.run("delete from doubts where id=?", (did,))
    return {"ok": True}


@router.delete("/answers/{aid}")
def delete_answer(aid: int, s=Depends(student_req)):
    with db() as c:
        a = c.one("select student_id, doubt_id from answers where id=?", (aid,))
        if not a: raise HTTPException(404, "This answer was removed")
        if a["student_id"] != s["id"]: raise HTTPException(403, "You can only delete your own answers")
        c.run("update doubts set best_answer=null where id=? and best_answer=?", (a["doubt_id"], aid))
        c.run("delete from answers where id=?", (aid,))
    return {"ok": True}
