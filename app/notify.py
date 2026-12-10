"""Notifications: an inbox in the app (the bell, with an unread count) and, for students who turned them on,
notifications on their phone or computer.

What students get:
- reply:   someone answered your doubt, a teacher answered it, your answer was marked best, the AI solution is
           ready. Sent straight away.
- study:   the daily reminder at the hour the student picked (only when there is something to do), an evening
           alert when a streak is about to end, and a weekly summary on Sunday evening.
- content: one daily digest of new lessons and tests for the student's class, and the board exam countdown at
           30, 7 and 1 days.
- news:    announcements the admin writes, for one class or everyone.

Between 10 pm and 7 am (India time) nothing is pushed to the phone; it waits in the inbox.
Scheduled jobs run from run_scheduled(), which the server calls every 10 minutes and a GitHub workflow calls
every hour. Each job is claimed in note_once, so a notification is never sent twice.
"""
import json, threading
from datetime import datetime, date, timedelta
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from .db import db, now
from .auth import student_req, GRADES
from .adminauth import admin
from .study import send_push, IST, due_cards, exam_for, get_setting, set_setting

router = APIRouter(prefix="/api/notes")
admin_router = APIRouter(prefix="/api/admin", dependencies=[Depends(admin)])
KEEP_DAYS = 60
LINKS = {"#/home", "#/subjects", "#/tests", "#/cards", "#/community", "#/plans", "#/refer", "#/progress", "#/notes"}


def quiet(at: datetime | None = None) -> bool:
    h = (at or datetime.now(IST)).hour
    return h >= 22 or h < 7

def once(c, sid: int, key: str) -> bool:
    """True the first time a (student, key) pair is claimed. student_id 0 is used for app-wide keys."""
    return bool(c.run("insert into note_once(student_id, k, created) values(?,?,?) on conflict do nothing", (sid, key, now())).rowcount)

def unread(c, sid: int) -> int:
    seen = c.val("select notes_seen from students where id=?", (sid,)) or 0
    return c.val("select count(*) n from notes where student_id=? and read=0 and created > ?", (sid, seen))

def notify(sids, kind: str, title: dict, body: dict, url: str = "#/home", push: bool = True, tag: str | None = None,
           at: datetime | None = None) -> list:
    """Put a notification in each student's inbox, and push it to their devices (in the background)."""
    sids = [x for x in dict.fromkeys(sids) if x]
    if not sids: return []
    with db() as c:   # nothing for students whose parent hasn't agreed yet
        ok = {r["id"] for r in c.all("select id from students where consent_at is not null or role='teacher'")}
    sids = [x for x in sids if x in ok]
    if not sids: return []
    t, b = json.dumps(title, ensure_ascii=False), json.dumps(body, ensure_ascii=False)
    with db() as c:
        ids = [(sid, c.val("insert into notes(student_id, kind, title, body, url, created) values(?,?,?,?,?,?) returning id",
                           (sid, kind, t, b, url, now()))) for sid in sids]
    if push and not quiet(at):
        def go():
            for sid, nid in ids:
                try:
                    with db() as c:
                        if not c.one("select 1 x from students where id=? and remind=1", (sid,)): continue
                        n = unread(c, sid)
                    send_push(sid, title, body, f"/?n={nid}{url}", tag or f"n{nid}", count=n)
                except Exception as e:
                    print("[notify]", e)
        threading.Thread(target=go, daemon=True).start()
    return [nid for _, nid in ids]


# ---------- the inbox ----------
def _row(r: dict, lang: str) -> dict:
    t, b = json.loads(r["title"]), json.loads(r["body"])
    return {"id": r["id"], "kind": r["kind"], "title": t.get(lang) or t["en"], "body": b.get(lang) or b["en"],
            "url": r["url"], "created": r["created"], "read": bool(r["read"])}

@router.get("")
def inbox(s=Depends(student_req)):
    """The latest notifications. Opening the inbox clears the unread count (each one stays highlighted until opened)."""
    with db() as c:
        rows = c.all("select * from notes where student_id=? order by created desc, id desc limit 60", (s["id"],))
        c.run("update students set notes_seen=? where id=?", (now(), s["id"]))
    return {"rows": [_row(r, s["lang"] or "en") for r in rows], "unread": 0}

@router.get("/count")
def count(s=Depends(student_req)):
    with db() as c: return {"unread": unread(c, s["id"])}

class ReadIn(BaseModel): ids: list[int] | None = None   # None marks all as read

@router.post("/read")
def mark_read(b: ReadIn, s=Depends(student_req)):
    with db() as c:
        if b.ids is None: c.run("update notes set read=1 where student_id=?", (s["id"],))
        else:
            for i in b.ids[:100]: c.run("update notes set read=1 where id=? and student_id=?", (i, s["id"]))
        return {"unread": unread(c, s["id"])}


# ---------- announcements from the admin ----------
class AnnounceIn(BaseModel): title: str; body: str = ""; grade: str = ""; url: str = "#/home"

def _audience(c, grade: str) -> list:
    if grade and grade not in GRADES: raise HTTPException(400, "Choose a class")
    sql, args = "select id from students where coalesce(disabled,0)=0", []
    if grade: sql += " and grade=?"; args.append(grade)
    return [r["id"] for r in c.all(sql, args)]

@admin_router.get("/announce")
def announce_info(grade: str = ""):
    with db() as c:
        return {"count": len(_audience(c, grade)), "history": c.all("select * from announcements order by created desc limit 20")}

@admin_router.post("/announce")
def announce(b: AnnounceIn):
    title, body = " ".join(b.title.split()), " ".join(b.body.split())
    if not 3 <= len(title) <= 80: raise HTTPException(400, "Write a title of 3 to 80 characters")
    if len(body) > 300: raise HTTPException(400, "Keep the message under 300 characters")
    if b.url not in LINKS: raise HTTPException(400, "Choose where the notification opens")
    with db() as c:
        sids = _audience(c, b.grade)
        if not sids: raise HTTPException(400, "No students in that class yet")
        c.run("insert into announcements(grade, title, body, url, sent, created) values(?,?,?,?,?,?)",
              (b.grade or None, title, body, b.url, len(sids), now()))
    notify(sids, "news", {"en": title}, {"en": body}, b.url, tag="news")
    return {"sent": len(sids), "quiet": quiet()}


# ---------- scheduled notifications ----------
DAILY = {   # chosen by day, so the wording changes from day to day
    "streak": [({"en": "🔥 Keep your {n}-day streak going, {f}", "mr": "🔥 {f}, तुमचा {n} दिवसांचा सलग अभ्यास चालू ठेवा"},
                {"en": "One short lesson today is all it takes.", "mr": "आज फक्त एक छोटा धडा पुरेसा आहे."}),
               ({"en": "{f}, day {m} is waiting 🔥", "mr": "{f}, दिवस {m} तुमची वाट पाहतोय 🔥"},
                {"en": "You've studied {n} days in a row. Don't stop now!", "mr": "तुम्ही सलग {n} दिवस अभ्यास केला आहे. आता थांबू नका!"}),
               ({"en": "Your streak: {n} days and counting", "mr": "तुमचा सलग अभ्यास: {n} दिवस"},
                {"en": "Ten minutes today keeps it alive.", "mr": "आज दहा मिनिटे दिल्यास तो चालू राहील."})],
    "start":  [({"en": "{f}, time for today's lesson 📚", "mr": "{f}, आजचा धडा पाहूया 📚"},
                {"en": "Start a streak with one short lesson.", "mr": "एका छोट्या धड्याने सलग अभ्यास सुरू करा."}),
               ({"en": "10 minutes, one topic, {f}", "mr": "{f}, १० मिनिटे, एक विषय"},
                {"en": "Small steps every day add up before the board exam.", "mr": "रोजचे छोटे टप्पे बोर्ड परीक्षेपर्यंत मोठा फरक करतात."}),
               ({"en": "Your next lesson is ready ✨", "mr": "तुमचा पुढचा धडा तयार आहे ✨"},
                {"en": "Pick up where you left off.", "mr": "जिथे थांबला होतात तिथून सुरू करा."})],
    "cards":  [({"en": "{d} flashcards to revise", "mr": "उजळणीसाठी {d} फ्लॅशकार्ड"},
                {"en": "Two minutes of revision helps you remember for the exam.", "mr": "दोन मिनिटांची उजळणी परीक्षेत लक्षात ठेवायला मदत करते."}),
               ({"en": "Quick revision? {d} cards are due", "mr": "पटकन उजळणी? {d} कार्ड बाकी आहेत"},
                {"en": "Revise them now, before you forget.", "mr": "विसरण्याआधी आताच उजळणी करा."})],
}

def _fill(text: dict, **kw) -> dict:
    return {k: v.format(**kw) for k, v in text.items()}

def streak_of(c, sid: int) -> tuple[int, bool]:
    """(streak, studied today), counted the same way as the student's stats."""
    days = {r["day"] for r in c.all("select day from activity where student_id=? and day >= ?",
                                    (sid, (date.today() - timedelta(days=400)).isoformat()))}
    today = date.today().isoformat() in days
    d0 = date.today() if today else date.today() - timedelta(days=1); n = 0
    while d0.isoformat() in days: n += 1; d0 -= timedelta(days=1)
    return n, today

def _push_students(c, extra: str = "", args=()) -> list:
    return c.all("select * from students s where s.remind=1 and coalesce(s.disabled,0)=0 "
                 "and exists (select 1 from push_subs p where p.student_id=s.id)" + extra, args)

def daily_reminders(at: datetime) -> int:
    """At the hour each student picked: a nudge only if there is something to do."""
    today, sent = at.date().isoformat(), 0
    with db() as c:
        jobs = []
        for st in _push_students(c, " and s.remind_hour=? and (s.reminded is null or s.reminded<>?)", (at.hour, today)):
            if not c.run("update students set reminded=? where id=? and (reminded is null or reminded<>?)", (today, st["id"], today)).rowcount:
                continue
            n, studied = streak_of(c, st["id"]); dc = due_cards(c, st, limit=0); d = dc["n_due"] + dc["n_new"]
            pool = DAILY["cards"] if studied else DAILY["streak"] if n else DAILY["start"]
            if studied and not d: continue
            title, body = pool[(at.toordinal() + st["id"]) % len(pool)]
            kw = {"f": st["name"].split()[0], "n": n, "m": n + 1, "d": d}
            title, body = _fill(title, **kw), _fill(body, **kw)
            ex = exam_for(c, st["grade"])
            if ex and ex["days"] <= 120:
                body = {"en": body["en"] + f" {ex['days']} days to the exam.", "mr": body["mr"] + f" परीक्षेला {ex['days']} दिवस."}
            jobs.append((st["id"], title, body, "#/cards" if studied else "#/home"))
    for sid, title, body, url in jobs:
        notify([sid], "study", title, body, url, tag="study", at=at); sent += 1
    return sent

def streak_alerts(at: datetime) -> int:
    """At 9 pm: the streak ends at midnight unless they study. Skipped for anyone reminded at 8 pm or later."""
    if at.hour != 21: return 0
    today, jobs = at.date().isoformat(), []
    with db() as c:
        for st in _push_students(c, " and s.remind_hour < 20"):
            n, studied = streak_of(c, st["id"])
            if studied or n < 2 or not once(c, st["id"], f"streak:{today}"): continue
            jobs.append((st["id"], {"en": f"⏰ Your {n}-day streak ends at midnight", "mr": f"⏰ तुमचा {n} दिवसांचा सलग अभ्यास आज रात्री संपेल"},
                         {"en": "Watch one short lesson to keep it.", "mr": "तो टिकवण्यासाठी एक छोटा धडा पाहा."}))
    for sid, title, body in jobs: notify([sid], "study", title, body, "#/home", tag="study", at=at)
    return len(jobs)

def weekly_summary(at: datetime) -> int:
    """Sunday 6 pm, for everyone who studied in the last 30 days."""
    if at.weekday() != 6 or at.hour != 18: return 0
    week, since = at.date().isocalendar(), (date.today() - timedelta(days=6)).isoformat()
    key, jobs = f"week:{week[0]}-{week[1]}", []
    with db() as c:
        for st in c.all("select id, name from students s where coalesce(s.disabled,0)=0 and exists "
                        "(select 1 from activity a where a.student_id=s.id and a.day >= ?)", ((date.today() - timedelta(days=30)).isoformat(),)):
            if not once(c, st["id"], key): continue
            a = c.one("select count(*) days, coalesce(sum(secs),0) secs from activity where student_id=? and day >= ?", (st["id"], since))
            lessons = c.val("select count(*) n from progress where student_id=? and updated >= ?", (st["id"], now() - 7 * 86400))
            mins = round((a["secs"] or 0) / 60)
            if a["days"]:
                title = {"en": "Your week in review 📊", "mr": "तुमचा आठवड्याचा आढावा 📊"}
                body = {"en": f"{a['days']} days studied · {mins} min · {lessons} lessons. " + ("Brilliant week!" if a["days"] >= 5 else "Keep it up!"),
                        "mr": f"{a['days']} दिवस अभ्यास · {mins} मिनिटे · {lessons} धडे. " + ("जबरदस्त आठवडा!" if a["days"] >= 5 else "असेच चालू ठेवा!")}
            else:
                title = {"en": "A fresh week starts tomorrow", "mr": "उद्यापासून नवा आठवडा"}
                body = {"en": "One lesson a day is enough. You've got this!", "mr": "रोज एक धडा पुरेसा आहे. तुम्ही हे करू शकता!"}
            jobs.append((st["id"], title, body))
    for sid, title, body in jobs: notify([sid], "study", title, body, "#/progress", tag="week", at=at)
    return len(jobs)

def exam_alerts(at: datetime) -> int:
    """9 am, when the board exam is 30, 7 or 1 days away."""
    if at.hour != 9: return 0
    n = 0
    for g in GRADES:
        with db() as c:
            ex = exam_for(c, g)
            if not ex or ex["days"] not in (30, 7, 1): continue
            sids = [r["id"] for r in c.all("select id from students where grade=? and coalesce(disabled,0)=0", (g,))
                    if once(c, r["id"], f"exam:{ex['date']}:{ex['days']}")]
        d = ex["days"]
        title = {"en": "Board exam tomorrow! 💪" if d == 1 else f"{d} days to the board exam",
                 "mr": "उद्या बोर्ड परीक्षा! 💪" if d == 1 else f"बोर्ड परीक्षेला {d} दिवस"}
        body = {"en": "Revise your flashcards and sleep well. All the best!" if d == 1 else
                      ("Time for full mock papers: one a day." if d == 7 else "Start revising chapter by chapter. Make a plan today."),
                "mr": "फ्लॅशकार्डची उजळणी करा आणि छान झोप घ्या. शुभेच्छा!" if d == 1 else
                      ("आता रोज एक पूर्ण सराव पेपर सोडवा." if d == 7 else "प्रकरणानुसार उजळणी सुरू करा. आजच योजना करा.")}
        notify(sids, "content", title, body, "#/cards" if d == 1 else "#/tests", tag="exam", at=at); n += len(sids)
    return n

# ids can be reused after a delete, so the key also carries something that changes with the item
_tkey = lambda r: f"topic:{r['id']}:{r['title_en']}"[:200]
_xkey = lambda r: f"test:{r['id']}:{int(r['created'] or 0)}"

def _digest_start(c):
    """First run: everything already there counts as old, so students don't get a flood."""
    for r in c.all("select distinct t.id, t.title_en from lessons l join topics t on t.id=l.topic_id"): once(c, 0, _tkey(r))
    for r in c.all("select id, created from tests where published=1"): once(c, 0, _xkey(r))
    set_setting(c, "digest_on", "1")

def content_digest(at: datetime) -> int:
    """5 pm: new lessons and tests per class, in one notification."""
    with db() as c:
        if not get_setting(c, "digest_on"): _digest_start(c); return 0
        if at.hour != 17 or not once(c, 0, f"digest:{at.date().isoformat()}"): return 0
        new = {g: {"subjects": {}, "tests": []} for g in GRADES}
        for r in c.all("select distinct t.id, t.title_en, su.grade, su.name_en, su.name_mr from lessons l join topics t on t.id=l.topic_id "
                       "join chapters ch on ch.id=t.chapter_id join subjects su on su.id=ch.subject_id"):
            if once(c, 0, _tkey(r)):
                k = new[r["grade"]]["subjects"].setdefault(r["name_en"], {"en": r["name_en"], "mr": r["name_mr"] or r["name_en"], "n": 0}); k["n"] += 1
        for r in c.all("select id, grade, title_en, title_mr, created from tests where published=1"):
            if once(c, 0, _xkey(r)): new[r["grade"]]["tests"].append(r)
        audience = {g: [r["id"] for r in c.all("select id from students where grade=? and coalesce(disabled,0)=0", (g,))] for g in GRADES}
    sent = 0
    for g, x in new.items():
        subs, tests = list(x["subjects"].values()), x["tests"]
        if not (subs or tests) or not audience[g]: continue
        lessons = sum(s["n"] for s in subs)
        parts_en, parts_mr = [], []
        if lessons:
            parts_en.append(f"{lessons} new lesson{'s' if lessons > 1 else ''} in " + ", ".join(s["en"] for s in subs[:3]))
            parts_mr.append(", ".join(s["mr"] for s in subs[:3]) + f" मध्ये {lessons} नवीन धडे")
        if tests:
            parts_en.append(f"new test: {tests[0]['title_en']}" if len(tests) == 1 else f"{len(tests)} new tests")
            parts_mr.append(f"नवीन चाचणी: {tests[0]['title_mr'] or tests[0]['title_en']}" if len(tests) == 1 else f"{len(tests)} नवीन चाचण्या")
        en = "; ".join(parts_en); body = {"en": en[:1].upper() + en[1:] + ".", "mr": "; ".join(parts_mr) + "."}
        notify(audience[g], "content", {"en": "New in your class ✨", "mr": "तुमच्या वर्गासाठी नवीन ✨"}, body,
               "#/subjects" if lessons else "#/tests", tag="content", at=at)
        sent += len(audience[g])
    return sent

def cleanup():
    with db() as c:
        c.run("delete from notes where created < ?", (now() - KEEP_DAYS * 86400,))
        c.run("delete from note_once where student_id<>0 and created < ?", (now() - KEEP_DAYS * 86400,))
        c.run("delete from signed_out where exp < ?", (now(),))

def run_scheduled(at: datetime | None = None) -> int:
    at = at or datetime.now(IST); n = 0
    for job in (daily_reminders, streak_alerts, weekly_summary, exam_alerts, content_digest):
        try: n += job(at)
        except Exception as e: print("[notify]", job.__name__, e)
    if at.hour == 3: cleanup()
    return n
