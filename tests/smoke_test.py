"""End-to-end smoke test. Runs on SQLite by default, or on Postgres when DATABASE_URL is set
(CI runs both). Covers: sign-up with profile, sign-in, profile edit, password change,
progress, content kept per class (Std 8/9/10), signed video links, the admin API (overview, students, CSV,
edit, disable, reset, subjects/chapters/topics/quiz/upload) and the PWA files."""
import hashlib, re
import os, sys, tempfile, uuid, time
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
os.environ["ADMIN_TOKEN"] = "test-admin-token"
os.environ["PAYMENTS_DEMO"] = "1"   # buy without paying (switched off unless set)
os.environ["CLIENT_IP_HEADER"] = "true-client-ip"   # the tests act as the trusted proxy that sets the visitor address
os.environ["SITE_URL"] = "https://conceptlab.example"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fastapi.testclient import TestClient
from fastapi import HTTPException
from app.main import app

class _Client(TestClient):
    """New accounts get a parent's consent straight away, so the other sections can test the app itself
    (the consent section below uses the plain client `raw`)."""
    def post(self, url, *a, **kw):
        r = super().post(url, *a, **kw)
        if url == "/api/auth/register" and r.status_code == 200:
            ok = super().post("/api/consent/screen", json={"parent_name": "Test Parent", "relation": "mother", "phone": "9876543210", "agree": True},
                              headers={"Authorization": f"Bearer {r.json()['token']}"})
            assert ok.status_code == 200, ok.text
        return r
c = _Client(app); raw = TestClient(app)
A = {"X-Admin-Token": "test-admin-token"}
h = c.get("/api/health").json(); assert h["ok"], h
print("database:", h["db"])
assert c.get("/api/tree").status_code == 401, "content needs an account"
assert c.get("/api/admin/content?grade=10", headers=A).json()["grades"]["10"]["subjects"] >= 3, "demo content should load"

# --- sign-up validation and gate ---
email = f"riya.{uuid.uuid4().hex[:8]}@example.com"
base = {"name": "Riya Patil", "email": email, "password": "mangoes2026", "school": "Sharada Vidyalaya, Pune", "grade": "10", "lang": "en"}
assert c.get("/api/stats").status_code == 401, "features need an account"
assert c.get("/api/topics/1").status_code == 401
for bad, why in [({"password": "short1"}, "short"), ({"password": "onlyletters"}, "no digits"), ({"school": ""}, "school"),
                 ({"grade": "7"}, "class"), ({"name": " "}, "name"), ({"email": "nope"}, "email")]:
    r = c.post("/api/auth/register", json={**base, **bad}); assert r.status_code == 400, (why, r.text)
r = c.post("/api/auth/register", json=base); assert r.status_code == 200, r.text
tok, user = r.json()["token"], r.json()["user"]
assert user["school"] == "Sharada Vidyalaya, Pune" and user["grade"] == "10" and "pw_hash" not in user
assert c.post("/api/auth/register", json=base).status_code == 409, "duplicate email"
H = {"Authorization": f"Bearer {tok}"}

# --- sign-in ---
assert c.post("/api/auth/login", json={"email": email, "password": "wrong-pass1"}).status_code == 400
r = c.post("/api/auth/login", json={"email": email.upper(), "password": "mangoes2026"}); assert r.status_code == 200, r.text

# --- profile edit is stored; the class can't be changed by the student ---
r = c.put("/api/me", json={"name": "Riya S. Patil", "school": "New English School", "lang": "mr"}, headers=H); assert r.status_code == 200, r.text
me = c.get("/api/me", headers=H).json()
assert (me["name"], me["school"], me["grade"], me["lang"]) == ("Riya S. Patil", "New English School", "10", "mr"), me
assert c.put("/api/me", json={"name": "Riya S. Patil", "school": "New English School", "grade": "9"}, headers=H).status_code == 403
assert c.put("/api/me", json={"name": "Riya S. Patil", "school": "New English School", "grade": "10"}, headers=H).status_code == 200
assert c.get("/api/me", headers=H).json()["grade"] == "10"
assert c.put("/api/me/lang", json={"lang": "en"}, headers=H).json()["lang"] == "en"
# the admin moves her to Std 9 (only the admin can)
rid = c.get("/api/admin/students", params={"q": email}, headers=A).json()["rows"][0]["id"]
assert c.put(f"/api/admin/students/{rid}", json={"name": "Riya S. Patil", "school": "New English School", "grade": "9", "lang": "en"}, headers=A).status_code == 200

# --- each class sees only its own content ---
assert c.get("/api/tree", headers=H).json() == [], "the demo content is Std 10, so a Std 9 student sees none of it"
std10_topic = c.get("/api/admin/content?grade=10", headers=A).json()["subjects"][0]["chapters"][0]["topics"][0]["id"]
assert c.get(f"/api/topics/{std10_topic}", headers=H).status_code == 403
assert c.post("/api/progress", json={"topic_id": std10_topic, "watched": 1}, headers=H).status_code == 403
assert c.get("/api/stats", headers=H).json()["total"] == 0
c.put(f"/api/admin/students/{rid}", json={"name": "Riya S. Patil", "school": "New English School", "grade": "10", "lang": "en"}, headers=A)
tr = c.get("/api/tree", headers=H).json()
assert len(tr) >= 3 and tr[0]["chapters"][0]["topics"][0]["visual"] is True, "demo topics have visual lessons"

# --- progress and stats ---
tid = c.get("/api/tree", headers=H).json()[0]["chapters"][0]["topics"][0]["id"]
assert c.get(f"/api/topics/{tid}", headers=H).json()["locked"] is False
assert c.post("/api/progress", json={"topic_id": tid, "watched": 1}, headers=H).status_code == 200
assert c.post("/api/progress", json={"topic_id": tid, "score": 50}, headers=H).status_code == 200
st = c.get("/api/stats", headers=H).json()
assert st["completed"] == 1 and st["streak"] == 1 and len(st["revise"]) == 1 and st["total"] == 12, st

# --- password change signs out other sessions ---
r = c.post("/api/me/password", json={"current": "mangoes2026", "new": "guavas2027"}, headers=H); assert r.status_code == 200, r.text
assert c.get("/api/me", headers=H).status_code == 401, "old token must stop working"
H = {"Authorization": f"Bearer {r.json()['token']}"}
assert c.get("/api/me", headers=H).status_code == 200
assert c.post("/api/auth/login", json={"email": email, "password": "guavas2027"}).status_code == 200

# --- admin API ---
assert c.get("/api/admin/overview").status_code == 401
assert c.get("/api/admin/overview", headers={"X-Admin-Token": "nope"}).status_code == 401
ov = c.get("/api/admin/overview", headers=A).json()
assert ov["students"] >= 1 and ov["active_today"] >= 1 and ov["content"]["topics"] == 12, ov
lst = c.get("/api/admin/students", params={"q": "riya", "grade": "10"}, headers=A).json()
assert any(r["email"] == email for r in lst["rows"]), lst
sid = next(r["id"] for r in lst["rows"] if r["email"] == email)
assert c.get("/api/admin/students", params={"grade": "8", "q": email}, headers=A).json()["total"] == 0
d = c.get(f"/api/admin/students/{sid}", headers=A).json(); assert d["stats"]["completed"] == 1, d
csv = c.get("/api/admin/students.csv", headers=A); assert csv.status_code == 200 and email in csv.text and "New English School" in csv.text
r = c.put(f"/api/admin/students/{sid}", json={"name": "Riya Patil", "school": "New English School", "grade": "10", "disabled": True}, headers=A)
assert r.status_code == 200 and r.json()["student"]["disabled"] is True, r.text
assert c.get("/api/me", headers=H).status_code == 401, "disabled student is signed out"
assert c.post("/api/auth/login", json={"email": email, "password": "guavas2027"}).status_code == 403
c.put(f"/api/admin/students/{sid}", json={"name": "Riya Patil", "school": "New English School", "grade": "10", "disabled": False}, headers=A)
temp = c.post(f"/api/admin/students/{sid}/reset-password", headers=A).json()["password"]
assert c.post("/api/auth/login", json={"email": email, "password": "guavas2027"}).status_code == 400
assert c.post("/api/auth/login", json={"email": email, "password": temp}).status_code == 200
H = {"Authorization": f"Bearer {c.post('/api/auth/login', json={'email': email, 'password': temp}).json()['token']}"}

# --- admin builds Std 9 content without any JSON ---
assert c.post("/api/import", json={"subjects": []}, headers=A).status_code in (404, 405), "manifest import is gone"
r = c.post("/api/admin/subjects", json={"grade": "9", "name_en": "Mathematics", "name_mr": "गणित"}, headers=A); assert r.status_code == 200, r.text
sub9 = r.json()["id"]
assert c.post("/api/admin/subjects", json={"grade": "9", "name_en": "mathematics"}, headers=A).status_code == 409, "same name twice in one class"
r8 = c.post("/api/admin/subjects", json={"grade": "8", "name_en": "Mathematics"}, headers=A); assert r8.status_code == 200, "another class may reuse the name"
assert c.delete(f"/api/admin/subjects/{r8.json()['id']}", headers=A).status_code == 200
assert c.post("/api/admin/subjects", json={"grade": "7", "name_en": "X"}, headers=A).status_code == 400
ch9 = c.post(f"/api/admin/subjects/{sub9}/chapters", json={"title_en": "Sets"}, headers=A).json()["id"]
assert c.post(f"/api/admin/subjects/{sub9}/chapters", json={"number": 1, "title_en": "Again"}, headers=A).status_code == 409
assert c.put(f"/api/admin/chapters/{ch9}", json={"number": 1, "title_en": "Sets and Venn diagrams"}, headers=A).status_code == 200
t9 = c.post(f"/api/admin/chapters/{ch9}/topics", json={"title_en": "Union of sets"}, headers=A).json()["id"]
assert c.put(f"/api/admin/topics/{t9}", json={"title_en": "Union and intersection"}, headers=A).status_code == 200
q = {"q": {"en": "A = {1,2}, B = {2,3}. A ∪ B?"}, "options": {"en": ["{2}", "{1,2,3}", "{1,3}", "{}"]}, "answer": 1}
assert c.put(f"/api/admin/topics/{t9}/questions", json={"questions": [{**q, "answer": 9}]}, headers=A).status_code == 400
assert c.put(f"/api/admin/topics/{t9}/questions", json={"questions": [q]}, headers=A).json()["questions"] == 1
up = c.post(f"/api/topics/{t9}/lessons", data={"lang": "en"}, files={"video": ("sets.mp4", b"0" * 2048, "video/mp4")}, headers=A).json()
assert up["grade"] == "9", up
ac = c.get("/api/admin/content?grade=9", headers=A).json()
assert ac["grades"]["9"] == {"subjects": 1, "topics": 1, "lessons": 1}, ac["grades"]
lesson = ac["subjects"][0]["chapters"][0]["topics"][0]["lessons"][0]; fname = lesson["video"]
assert c.get(lesson["video_url"]).status_code == 200 and c.get(lesson["video_url"], headers={"Range": "bytes=0-99"}).status_code == 206
assert c.get(f"/media/{fname}").status_code == 403, "unsigned video link"
assert c.get(lesson["video_url"].replace("&s=", "&s=0")).status_code == 403, "tampered video link"
# Std 10 student (Riya) can't reach the Std 9 lesson; a Std 9 student can
assert c.get(f"/api/topics/{t9}", headers=H).status_code == 403
assert all(s["name_en"] != "Mathematics" or s["id"] != sub9 for s in c.get("/api/tree", headers=H).json())
r9 = c.post("/api/auth/register", json={**base, "email": f"aarav.{uuid.uuid4().hex[:8]}@example.com", "grade": "9"}).json()
H9 = {"Authorization": f"Bearer {r9['token']}"}
tree9 = c.get("/api/tree", headers=H9).json()
assert [s["id"] for s in tree9] == [sub9] and tree9[0]["chapters"][0]["topics"][0]["langs"] == "en", tree9
tp = c.get(f"/api/topics/{t9}", headers=H9).json()
assert tp["title_en"] == "Union and intersection" and len(tp["questions"]) == 1 and c.get(tp["lessons"][0]["video_url"]).status_code == 200, tp
assert c.get(f"/api/topics/{std10_topic}", headers=H9).status_code == 403
# one shared video with an English and a Marathi voice
mp3 = lambda n: {"audio": (n, b"1" * 1024, "audio/mpeg")}
assert c.post(f"/api/topics/{t9}/lessons", data={"lang": "all"}, files=mp3("v.mp3"), headers=A).status_code == 400, "shared row needs a video"
assert c.post(f"/api/topics/{t9}/lessons", data={"lang": "en"}, headers=A).status_code == 400, "nothing to upload"
assert c.post(f"/api/topics/{t9}/lessons", data={"lang": "en"}, files={"audio": ("v.exe", b"1", "x")}, headers=A).status_code == 400
assert c.post(f"/api/topics/{t9}/lessons", data={"lang": "all"}, files={"video": ("silent.mp4", b"0" * 2048, "video/mp4")}, headers=A).status_code == 200
assert c.post(f"/api/topics/{t9}/lessons", data={"lang": "en"}, files={**mp3("en.mp3"), "subs": ("en.vtt", b"WEBVTT\n", "text/vtt")}, headers=A).status_code == 200
assert c.post(f"/api/topics/{t9}/lessons", data={"lang": "mr"}, files=mp3("mr.m4a"), headers=A).status_code == 200
ls = {l["lang"]: l for l in c.get(f"/api/topics/{t9}", headers=H9).json()["lessons"]}
assert ls["all"]["video_url"] and not ls["en"]["video_url"] and ls["en"]["audio_url"] and ls["en"]["subs_url"] and ls["mr"]["audio_url"], ls
assert c.get(ls["mr"]["audio_url"]).status_code == 200 and c.get(ls["all"]["video_url"]).status_code == 200
assert c.get("/api/tree", headers=H9).json()[0]["chapters"][0]["topics"][0]["langs"] == "all,en,mr"
# a new English voice replaces the old one (file deleted) and keeps the subtitles
r = c.post(f"/api/topics/{t9}/lessons", data={"lang": "en"}, files=mp3("en.mpeg"), headers=A)
assert r.status_code == 200 and r.json()["audio_url"].split("?")[0].endswith(".mp3"), "MPEG audio is accepted and stored as .mp3"
assert c.post(f"/api/topics/{t9}/lessons", data={"lang": "en"}, files=mp3("en2.mp3"), headers=A).status_code == 200
en2 = [l for l in c.get(f"/api/topics/{t9}", headers=H9).json()["lessons"] if l["lang"] == "en"][0]
assert en2["subs_url"] and en2["audio_url"] != ls["en"]["audio_url"] and c.get(ls["en"]["audio_url"]).status_code == 404
assert c.get(en2["audio_url"]).status_code == 200
assert c.post("/api/progress", json={"topic_id": t9, "watched": 1, "secs": 90}, headers=H9).status_code == 200
assert c.post("/api/progress", json={"topic_id": t9, "score": 100, "secs": 5000}, headers=H9).status_code == 200   # capped at 600 s
st9 = c.get("/api/stats", headers=H9).json(); assert st9["completed"] == 1 and st9["today"] is True and st9["streak"] == 1, st9
assert sum(st9["week"]) == 690 and len(st9["week"]) == 7 and st9["best_streak"] == 1 and st9["perfect"] is True, st9
# deleting a subject removes its chapters, topics, videos (files too) and progress
assert c.delete(f"/api/admin/subjects/{sub9}", headers=A).status_code == 200
assert c.get("/api/tree", headers=H9).json() == [] and c.get("/api/stats", headers=H9).json()["total"] == 0
assert c.get(lesson["video_url"]).status_code == 404, "video file deleted with its subject"
assert c.get(f"/api/topics/{t9}", headers=H9).status_code == 404

# --- community: doubts per class, answers, verified teachers, admin moderation ---
assert c.get("/api/community").status_code == 401
sci10 = next(s["id"] for s in c.get("/api/tree", headers=H).json() if s["name_en"].startswith("Science"))
assert c.post("/api/community", json={"title": "Why?"}, headers=H).status_code == 400, "question too short"
r = c.post("/api/community", json={"title": "Why is rusting a slow oxidation reaction?", "body": "I don't get it.", "subject_id": sci10}, headers=H)
assert r.status_code == 200, r.text; did = r.json()["id"]
assert c.post("/api/community", json={"title": "A valid length question", "subject_id": 999999}, headers=H).status_code == 400, "subject of another class"
L = c.get("/api/community", headers=H).json()
assert L["grade"] == "10" and L["rows"][0]["id"] == did and L["rows"][0]["mine"] and L["rows"][0]["author"] == "Riya P.", L["rows"][0]
assert c.get("/api/community?filter=unanswered", headers=H).json()["total"] >= 1
# a Std 9 student neither sees nor answers Std 10 doubts
assert all(d["id"] != did for d in c.get("/api/community", headers=H9).json()["rows"])
assert c.get(f"/api/community/{did}", headers=H9).status_code == 403
assert c.post(f"/api/community/{did}/answers", json={"body": "Hi"}, headers=H9).status_code == 403
assert c.post(f"/api/community/{did}/answers", json={"body": "Answering myself"}, headers=H).status_code == 403, "the asker cannot answer"
# another Std 10 student answers; the asker marks it best; only the author can delete it
r10 = c.post("/api/auth/register", json={**base, "email": f"neha.{uuid.uuid4().hex[:8]}@example.com", "name": "Neha Kulkarni"}).json()
HN = {"Authorization": f"Bearer {r10['token']}"}
a1 = c.post(f"/api/community/{did}/answers", json={"body": "Iron reacts with oxygen and water slowly."}, headers=HN).json()["id"]
assert c.post(f"/api/community/{did}/best", json={"answer_id": a1}, headers=HN).status_code == 403
assert c.post(f"/api/community/{did}/best", json={"answer_id": a1}, headers=H).status_code == 200
assert c.delete(f"/api/community/answers/{a1}", headers=H).status_code == 403
# the admin makes Neha a verified teacher: her answers get the badge and she can answer any class
nid = r10["user"]["id"]
st = c.get(f"/api/admin/students/{nid}", headers=A).json()["student"]
assert st["role"] == "student"
assert c.put(f"/api/admin/students/{nid}", json={**{k: st[k] for k in ("name", "school", "grade", "board", "lang")}, "role": "teacher"}, headers=A).status_code == 200
assert c.get("/api/me", headers=HN).json()["role"] == "teacher"
a2 = c.post(f"/api/community/{did}/answers", json={"body": "Teacher note: it needs both air and moisture."}, headers=HN).json()["id"]
D = c.get(f"/api/community/{did}", headers=H).json()
assert D["solved"] and [a["id"] for a in D["answer_list"]] == [a1, a2] and D["answer_list"][1]["teacher"] and D["answer_list"][1]["author"] == "Neha Kulkarni", D
assert c.get("/api/community?grade=9", headers=HN).json()["grade"] == "9", "teachers can open other classes"
assert c.get("/api/community?grade=9", headers=H).json()["grade"] == "10", "students stay in their class"
# admin sees and deletes answers and doubts
M = c.get("/api/admin/community?grade=10", headers=A).json()
assert any(d["id"] == did and d["answers"] == 2 and d["email"] == email for d in M["rows"]) and M["counts"]["teachers"] >= 1, M
assert len(c.get(f"/api/admin/community/{did}", headers=A).json()["answer_list"]) == 2
assert c.delete(f"/api/admin/community/answers/{a1}", headers=A).status_code == 200
D = c.get(f"/api/community/{did}", headers=H).json(); assert not D["solved"] and len(D["answer_list"]) == 1
assert c.delete(f"/api/admin/community/{did}", headers=A).status_code == 200
assert c.get(f"/api/community/{did}", headers=H).status_code == 404 and c.get("/api/admin/community", headers=A).status_code == 200
assert c.get("/api/admin/community").status_code == 401
# --- photo doubts: upload is re-encoded (no EXIF/GPS), owned, attached once, removed with its doubt ---
import io, json as _json
from PIL import Image
from app import community as cm
def _photo(fmt="JPEG"):
    im = Image.new("RGB", (3000, 1500), "white"); b = io.BytesIO(); ex = Image.Exif(); ex[0x010F] = "SecretCam"; ex[0x8825] = {1: "N", 2: (18.0, 31.0, 0.0)}
    im.save(b, fmt, exif=ex) if fmt == "JPEG" else im.save(b, fmt); return b.getvalue()
assert b"SecretCam" in _photo()
assert c.post("/api/community/photo", files={"photo": ("x.jpg", _photo(), "image/jpeg")}).status_code == 401
assert c.post("/api/community/photo", files={"photo": ("x.jpg", b"not an image", "image/jpeg")}, headers=H).status_code == 400
r = c.post("/api/community/photo", files={"photo": ("q.jpg", _photo(), "image/jpeg")}, headers=H); assert r.status_code == 200, r.text
ph = r.json(); assert cm.PHOTO_NAME.match(ph["name"])
img = c.get(ph["url"]); assert img.status_code == 200 and b"SecretCam" not in img.content
got = Image.open(io.BytesIO(img.content)); assert got.format == "JPEG" and max(got.size) == 2000 and not got.getexif(), (got.size, dict(got.getexif()))
assert c.get("/media/" + ph["name"]).status_code == 403, "photos need a signed link"
png = c.post("/api/community/photo", files={"photo": ("w.png", _photo("PNG"), "image/png")}, headers=HN).json()
assert c.post("/api/community", json={"title": "Solve question 4 from the photo", "photo": png["name"]}, headers=H).status_code == 400, "someone else's photo"
r = c.post("/api/community", json={"title": "Solve question 4 from the photo", "photo": ph["name"], "subject_id": sci10}, headers=H)
assert r.status_code == 200, r.text; pdid = r.json()["id"]
assert c.post("/api/community", json={"title": "Same photo posted twice", "photo": ph["name"]}, headers=H).status_code == 400, "a photo is attached once"
P = c.get(f"/api/community/{pdid}", headers=H).json()
assert P["photo"] and P["ai"] is None and not P["has_ai"] and P["ai_on"] is False, P
assert next(d for d in c.get("/api/community", headers=H).json()["rows"] if d["id"] == pdid)["photo"]
# an answer can be just a photo of worked steps
assert c.post(f"/api/community/{pdid}/answers", json={"body": ""}, headers=HN).status_code == 400
r = c.post(f"/api/community/{pdid}/answers", json={"body": "", "photo": png["name"]}, headers=HN); assert r.status_code == 200, r.text
pa = r.json()["id"]
P = c.get(f"/api/community/{pdid}", headers=H).json(); assert P["answer_list"][0]["photo"], P
assert c.get(f"/api/admin/community/{pdid}", headers=A).json()["answer_list"][0]["photo_url"]
# AI solution: off without a key; with one, it sends the photo, is stored once and shared with the class
assert c.post(f"/api/community/{pdid}/solve", headers=H).status_code == 503
sent = []
class _Resp(io.BytesIO): pass
def _fake(req, timeout=0):
    sent.append(_json.loads(req.data)); return _Resp(_json.dumps({"stop_reason": "end_turn", "content": [
        {"type": "thinking", "thinking": ""}, {"type": "text", "text": "Find x.\n1. **Step** one\n\nAnswer: x = 4"}]}).encode())
os.environ["ANTHROPIC_API_KEY"] = "test-key"; real = cm.urllib.request.urlopen; cm.urllib.request.urlopen = _fake
try:
    assert c.post(f"/api/community/{pdid}/solve", headers=H9).status_code == 403, "other classes can't"
    r = c.post(f"/api/community/{pdid}/solve", headers=HN); assert r.status_code == 200, r.text
    assert r.json()["ai"] == "Find x.\n1. Step one\n\nAnswer: x = 4", r.json()
    body = sent[0]; blocks = body["messages"][0]["content"]
    assert blocks[0]["type"] == "image" and blocks[0]["source"]["media_type"] == "image/jpeg" and body["fallbacks"] == "default", body.keys()
    assert "<doubt>" in blocks[1]["text"] and "English" in body["system"]
    assert c.post(f"/api/community/{pdid}/solve", headers=H).json()["ai"].endswith("x = 4") and len(sent) == 1, "written once"
    assert c.get(f"/api/community/{pdid}", headers=H).json()["ai"]
    # a Marathi doubt gets a Marathi solution; a refusal leaves nothing stored
    mdid = c.post("/api/community", json={"title": "गंज का लागतो? कृपया समजावून सांगा"}, headers=H).json()["id"]
    cm.urllib.request.urlopen = lambda req, timeout=0: (sent.append(_json.loads(req.data)), _Resp(b'{"stop_reason":"refusal","content":[]}'))[1]
    assert c.post(f"/api/community/{mdid}/solve", headers=H).status_code == 422 and "Marathi" in sent[-1]["system"]
    M2 = c.get(f"/api/community/{mdid}", headers=H).json(); assert M2["ai"] is None and not M2["ai_busy"], M2
    assert c.delete(f"/api/admin/community/{pdid}/ai", headers=A).status_code == 200
    assert c.get(f"/api/community/{pdid}", headers=H).json()["ai"] is None
finally:
    cm.urllib.request.urlopen = real; os.environ.pop("ANTHROPIC_API_KEY", None)
c.delete(f"/api/community/{mdid}", headers=H)
# deleting the doubt deletes both photo files; an unused upload is swept after a day
assert (cm.MEDIA / ph["name"]).exists() and (cm.MEDIA / png["name"]).exists()
assert c.delete(f"/api/community/{pdid}", headers=H).status_code == 200
assert not (cm.MEDIA / ph["name"]).exists() and not (cm.MEDIA / png["name"]).exists()
left = c.post("/api/community/photo", files={"photo": ("q.jpg", _photo(), "image/jpeg")}, headers=H).json()["name"]
from app.db import db as _db
with _db() as cc: cc.run("update photos set created=? where name=?", (time.time() - 90000, left)); cm.sweep_photos(cc)
assert not (cm.MEDIA / left).exists()
# students can delete their own doubt
d2 = c.post("/api/community", json={"title": "What is a balanced equation?"}, headers=H).json()["id"]
assert c.delete(f"/api/community/{d2}", headers=HN).status_code == 403 and c.delete(f"/api/community/{d2}", headers=H).status_code == 200

# --- admin reorders chapters (they are renumbered) and topics by dragging ---
so = c.post("/api/admin/subjects", json={"grade": "8", "name_en": "Order test"}, headers=A).json()["id"]
ch = [c.post(f"/api/admin/subjects/{so}/chapters", json={"number": n, "title_en": f"Ch {n}"}, headers=A).json()["id"] for n in (1, 2, 5)]
tp = [c.post(f"/api/admin/chapters/{ch[0]}/topics", json={"title_en": f"T{i}"}, headers=A).json()["id"] for i in range(3)]
assert c.put(f"/api/admin/subjects/{so}/chapter-order", json={"ids": ch[:2]}, headers=A).status_code == 400, "every chapter must be sent"
assert c.put(f"/api/admin/subjects/{so}/chapter-order", json={"ids": [ch[2], ch[0], ch[0]]}, headers=A).status_code == 400
assert c.put(f"/api/admin/subjects/{so}/chapter-order", json={"ids": [ch[2], ch[0], ch[1]]}, headers=A).status_code == 200
assert c.put(f"/api/admin/chapters/{ch[0]}/topic-order", json={"ids": [tp[2], tp[0], tp[1]]}, headers=A).status_code == 200
assert c.put(f"/api/admin/chapters/{ch[0]}/topic-order", json={"ids": [tp[2], 999999, tp[1]]}, headers=A).status_code == 400
assert c.put(f"/api/admin/chapters/{ch[0]}/topic-order", json={"ids": tp}).status_code == 401
s8 = [s for s in c.get("/api/admin/content?grade=8", headers=A).json()["subjects"] if s["id"] == so][0]
assert [(x["id"], x["number"]) for x in s8["chapters"]] == [(ch[2], 1), (ch[0], 2), (ch[1], 5)], s8["chapters"]
assert [t["id"] for t in s8["chapters"][1]["topics"]] == [tp[2], tp[0], tp[1]]
assert c.delete(f"/api/admin/subjects/{so}", headers=A).status_code == 200

# --- board-pattern tests: chapter test, timed attempt, auto-marked MCQs, self-checked written answers, rank ---
import io
sub = c.post("/api/admin/subjects", json={"grade": "9", "name_en": "Test subject"}, headers=A).json()["id"]
c1, c2 = [c.post(f"/api/admin/subjects/{sub}/chapters", json={"number": n, "title_en": f"Ch {n}"}, headers=A).json()["id"] for n in (1, 2)]
QS = [{"type": "mcq", "section": "Q.1 (A)", "marks": 1, "q": {"en": "2+2?"}, "options": {"en": ["3", "4", "5", "6"]}, "answer": 1},
      {"type": "written", "section": "Q.2", "marks": 3, "q": {"en": "Explain rust."}, "model": {"en": "Iron reacts with oxygen and water."}}]
T = {"grade": "9", "subject_id": sub, "chapter_id": c1, "title_en": "Ch 1 test", "minutes": 20, "published": True, "questions": QS}
assert c.post("/api/admin/tests", json={**T, "questions": [{"type": "mcq", "q": {"en": "x"}, "options": {"en": ["a"]}}]}, headers=A).status_code == 400
assert c.post("/api/admin/tests", json={**T, "grade": "10"}, headers=A).status_code == 400, "subject must be of the class"
t1 = c.post("/api/admin/tests", json=T, headers=A).json()["id"]
t2 = c.post("/api/admin/tests", json={**T, "chapter_id": c2, "title_en": "Ch 2 test"}, headers=A).json()["id"]
t3 = c.post("/api/admin/tests", json={**T, "chapter_id": None, "title_en": "Mock", "published": False}, headers=A).json()["id"]
r9 = c.post("/api/auth/register", json={**base, "email": f"n9.{uuid.uuid4().hex[:6]}@example.com", "grade": "9"}).json()
H9 = {"Authorization": f"Bearer {r9['token']}"}
L = c.get("/api/tests", headers=H9).json(); ids = {t["id"]: t for t in L["tests"]}
assert t1 in ids and t2 in ids and t3 not in ids, "unpublished tests are hidden"
assert not ids[t1]["locked"] and ids[t2]["locked"] and ids[t1]["marks"] == 4
assert c.get("/api/tests", headers=H).json()["tests"] == [] or all(x["id"] not in (t1, t2) for x in c.get("/api/tests", headers=H).json()["tests"]), "other classes don't see it"
assert c.post(f"/api/tests/{t2}/start", headers=H9).status_code == 403, "chapter 2 needs membership"
assert c.post(f"/api/tests/{t1}/start", headers=H).status_code == 403, "Std 10 can't take a Std 9 test"
st = c.post(f"/api/tests/{t1}/start", headers=H9).json(); aid = st["attempt"]
assert "answer" not in st["test"]["questions"][0] and "model" not in st["test"]["questions"][1], "answers stay hidden"
assert c.post(f"/api/attempts/{aid}/submit", json={"answers": [1], "final": False}, headers=H9).json()["ok"]
assert c.post(f"/api/tests/{t1}/start", headers=H9).json()["answers"] == [1, None], "autosaved answers come back"
assert c.get(f"/api/attempts/{aid}", headers=H9).status_code == 400
assert c.post(f"/api/attempts/{aid}/submit", json={"answers": [1, "Iron and oxygen"]}, headers=H).status_code == 404, "only your own attempt"
R1 = c.post(f"/api/attempts/{aid}/submit", json={"answers": [1, "Iron and oxygen"]}, headers=H9).json()
assert R1["status"] == "review" and R1["score"] == 1 and R1["items"][1]["model"]["en"].startswith("Iron")
R2 = c.post(f"/api/attempts/{aid}/marks", json={"marks": {"1": 9}}, headers=H9).json()
assert R2["status"] == "done" and R2["score"] == 4 and R2["rank"] == {"rank": 1, "of": 1, "mcq": True}, R2
assert c.post(f"/api/attempts/{aid}/submit", json={"answers": []}, headers=H9).status_code == 400
assert c.get("/api/tests", headers=H9).json()["tests"][0]["me"]["best"] == 100
# ranks count only the app-checked questions: full self-given marks on the written answer don't beat a right MCQ
rb = c.post("/api/auth/register", json={**base, "email": f"nb.{uuid.uuid4().hex[:6]}@example.com", "grade": "9"}).json(); HB = {"Authorization": f"Bearer {rb['token']}"}
ab = c.post(f"/api/tests/{t1}/start", headers=HB).json()["attempt"]
c.post(f"/api/attempts/{ab}/submit", json={"answers": [0, "Rust is red"]}, headers=HB)
RB = c.post(f"/api/attempts/{ab}/marks", json={"marks": {"1": 3}}, headers=HB).json()
assert RB["score"] == 3 and RB["rank"] == {"rank": 2, "of": 2, "mcq": True}, RB["rank"]
# after time is up (plus 2 minutes), new answers don't count: only those saved in time
rc = c.post("/api/auth/register", json={**base, "email": f"nc.{uuid.uuid4().hex[:6]}@example.com", "grade": "9"}).json(); HC = {"Authorization": f"Bearer {rc['token']}"}
ac = c.post(f"/api/tests/{t1}/start", headers=HC).json()["attempt"]
c.post(f"/api/attempts/{ac}/submit", json={"answers": [0], "final": False}, headers=HC)
with _db() as cc: cc.run("update attempts set started=? where id=?", (time.time() - 20 * 60 - 200, ac))
assert c.post(f"/api/attempts/{ac}/submit", json={"answers": [1], "final": False}, headers=HC).status_code == 400
RC = c.post(f"/api/attempts/{ac}/submit", json={"answers": [1, "late answer"]}, headers=HC).json()
assert RC["score"] == 0 and RC["items"][0]["given"] == 0 and RC["items"][1]["given"] is None, "late answers are ignored"

# --- past papers ---
pdf = ("p.pdf", io.BytesIO(b"%PDF-1.4 test"), "application/pdf")
assert c.post("/api/admin/papers", data={"grade": "9", "subject_id": sub, "year": 2024, "title_en": "March 2024"}, files={"file": ("x.exe", io.BytesIO(b"x"))}, headers=A).status_code == 400
p1 = c.post("/api/admin/papers", data={"grade": "9", "subject_id": sub, "year": 2024, "title_en": "March 2024", "free": "true"}, files={"file": pdf}, headers=A).json()["id"]
p2 = c.post("/api/admin/papers", data={"grade": "9", "subject_id": sub, "year": 2023, "title_en": "March 2023"}, files={"file": ("p.pdf", io.BytesIO(b"%PDF"), "application/pdf")}, headers=A).json()["id"]
P = {p["id"]: p for p in c.get("/api/tests", headers=H9).json()["papers"]}
assert P[p1]["file_url"] and not P[p1]["locked"] and P[p2]["locked"] and P[p2]["file_url"] is None
assert c.get(P[p1]["file_url"]).content.startswith(b"%PDF")
assert c.delete(f"/api/admin/papers/{p2}", headers=A).status_code == 200

# --- flashcards: admin saves cards, student reviews them (Leitner boxes) ---
tc = c.post(f"/api/admin/chapters/{c1}/topics", json={"title_en": "Rusting"}, headers=A).json()["id"]
assert c.put(f"/api/admin/topics/{tc}/cards", json={"cards": [{"f": {"en": ""}, "b": {"en": "x"}}]}, headers=A).status_code == 400
assert c.put(f"/api/admin/topics/{tc}/cards", json={"cards": [{"f": {"en": "Rust is"}, "b": {"en": "Iron oxide", "mr": "लोह ऑक्साइड"}}, {"f": {"en": "Q2"}, "b": {"en": "A2"}}]}, headers=A).json()["cards"] == 2
TC = c.get(f"/api/cards/topic/{tc}", headers=H9).json(); assert len(TC["cards"]) == 2 and TC["cards"][0]["b"]["mr"]
assert c.get(f"/api/cards/topic/{tc}", headers=H).status_code == 403
assert c.get("/api/cards/due", headers=H9).json()["n_new"] == 0, "cards appear once the lesson is watched"
c.post("/api/progress", json={"topic_id": tc, "watched": 1}, headers=H9)
D = c.get("/api/cards/due", headers=H9).json(); assert D["n_new"] == 2 and len(D["items"]) == 2, D
cid = TC["cards"][0]["id"]
assert c.post("/api/cards/review", json={"topic_id": tc, "card": cid, "ok": True}, headers=H9).json()["box"] == 1
assert c.post("/api/cards/review", json={"topic_id": tc, "card": cid, "ok": False}, headers=H9).json()["box"] == 0
assert c.get("/api/cards/due", headers=H9).json()["n_new"] == 1

# --- exam countdown and summary ---
from datetime import date as _d, timedelta as _td
assert c.put("/api/admin/exam", json={"grade": "9", "date": "soon"}, headers=A).status_code == 400
assert c.put("/api/admin/exam", json={"grade": "9", "date": (_d.today() + _td(days=40)).isoformat()}, headers=A).status_code == 200
S9 = c.get("/api/study/summary", headers=H9).json(); assert 39 <= S9["exam"]["days"] <= 41 and S9["tests"] == 2, S9
assert c.put("/api/admin/exam", json={"grade": "9", "date": ""}, headers=A).json()["exam"] is None

# --- refer and win: rewards wait for the invited friend's first payment ---
code = c.get("/api/refer", headers=H9).json()["code"]; assert len(code) == 6 and c.get("/api/refer", headers=H9).json()["code"] == code
assert c.post("/api/auth/register", json={**base, "email": "bad.ref@example.com", "ref": "NOPE99"}).status_code == 400
assert c.post("/api/auth/login", json={"email": "bad.ref@example.com", "password": "mangoes2026"}).status_code == 400, "no half-made account"
fr = c.post("/api/auth/register", json={**base, "email": f"fr.{uuid.uuid4().hex[:6]}@example.com", "grade": "9", "ref": code.lower()}).json()
HF = {"Authorization": f"Bearer {fr['token']}"}
assert fr["user"]["referred"] and not fr["user"]["premium"], "no free days for just signing up"
assert c.get("/api/refer", headers=H9).json()["joined"] == 1
o = c.post("/api/checkout", json={"plan": "monthly"}, headers=HF).json()
U = c.post("/api/checkout/verify", json={"order_id": o["order_id"]}, headers=HF).json(); assert U["premium"]
assert c.post("/api/checkout/verify", json={"order_id": o["order_id"]}, headers=HF).status_code == 400, "an order counts once"
assert U["valid_until"] > time.time() + 36 * 86400, "friend gets 30 + 7 days"
RF = c.get("/api/refer", headers=H9).json(); assert RF["paid"] == 1 and RF["days"] == 30
assert c.get("/api/me", headers=H9).json()["premium"], "the inviter got free membership"
o = c.post("/api/checkout", json={"plan": "monthly"}, headers=HF).json(); c.post("/api/checkout/verify", json={"order_id": o["order_id"]}, headers=HF)
assert c.get("/api/refer", headers=H9).json()["paid"] == 1, "rewarded once"

# --- reminders: push key, subscribe, settings, the hourly job ---
k = c.get("/api/push/key", headers=H9).json()["key"]; assert len(k) > 80 and c.get("/api/push/key", headers=H9).json()["key"] == k
assert c.post("/api/push/subscribe", json={"endpoint": "http://x", "keys": {}}, headers=H9).status_code == 400
assert c.post("/api/push/subscribe", json={"endpoint": "https://fcm.googleapis.com/fcm/send/abc", "keys": {"p256dh": "x", "auth": "y"}}, headers=H9).status_code == 200
assert c.put("/api/me/reminders", json={"remind": True, "hour": 3}, headers=H9).status_code == 400
assert c.put("/api/me/reminders", json={"remind": False, "hour": 20}, headers=H9).json()["remind_hour"] == 20
assert c.post("/api/admin/remind", headers=A).status_code == 200 and c.post("/api/admin/remind").status_code == 401
assert c.post("/api/push/unsubscribe", json={"endpoint": "https://fcm.googleapis.com/fcm/send/abc"}, headers=H9).status_code == 200

# --- offline viewing licence: only lessons the student can open, never past the membership ---
c.post(f"/api/topics/{tc}/lessons", data={"lang": "all"}, files={"video": ("v.mp4", io.BytesIO(b"\x00" * 64), "video/mp4")}, headers=A)
OL = c.get(f"/api/offline/{tc}", headers=H9).json(); assert OL["files"][0]["k"] == "v" and OL["exp"] > time.time() + 6 * 86400
assert c.get(f"/api/offline/{tc}", headers=H).status_code == 403
t2c = c.post(f"/api/admin/chapters/{c2}/topics", json={"title_en": "Paid"}, headers=A).json()["id"]
CK = c.post("/api/offline/check", json={"ids": [tc, t2c]}, headers=HF).json(); assert str(tc) in CK["ok"], CK
n9 = c.post("/api/auth/register", json={**base, "email": f"n9b.{uuid.uuid4().hex[:6]}@example.com", "grade": "9"}).json()
CK = c.post("/api/offline/check", json={"ids": [tc, t2c]}, headers={"Authorization": f"Bearer {n9['token']}"}).json(); assert CK["gone"] == [t2c], CK
assert c.delete(f"/api/admin/tests/{t1}", headers=A).status_code == 200
assert c.delete(f"/api/admin/subjects/{sub}", headers=A).status_code == 200

# --- notifications: inbox, doubt replies, announcements, scheduled reminders ---
from app import notify as nt
from datetime import datetime as _dt
pushed = []
nt.send_push = lambda sid, title, body, url, tag, count=None: pushed.append((sid, title["en"], url, tag, count)) or 1
def _wait_push(n=1):
    for _ in range(40):
        if len(pushed) >= n: return
        time.sleep(0.05)
def reg8(name):
    r = c.post("/api/auth/register", json={**base, "email": f"{name.split()[0].lower()}.{uuid.uuid4().hex[:6]}@example.com", "name": name, "grade": "8"}).json()
    return r["user"]["id"], {"Authorization": f"Bearer {r['token']}"}
s1, X1 = reg8("Kiran Jadhav"); s2, X2 = reg8("Mira Shah")
assert c.get("/api/notes", headers=X1).json()["rows"] == [] and c.get("/api/notes/count").status_code == 401
q = c.post("/api/community", json={"title": "What is a prime number exactly?"}, headers=X1).json()["id"]
a = c.post(f"/api/community/{q}/answers", json={"body": "A number with exactly two factors."}, headers=X2).json()["id"]
assert c.get("/api/notes/count", headers=X1).json()["unread"] == 1
assert c.post(f"/api/community/{q}/best", json={"answer_id": a}, headers=X1).status_code == 200
N2 = c.get("/api/notes", headers=X2).json()["rows"]; assert N2[0]["title"].startswith("⭐") and N2[0]["url"] == f"#/doubt/{q}", N2
N = c.get("/api/notes", headers=X1).json(); assert N["rows"][0]["title"] == "Mira S. answered your doubt" and not N["rows"][0]["read"], N
assert c.get("/api/notes/count", headers=X1).json()["unread"] == 0, "opening the inbox clears the count"
assert c.post("/api/notes/read", json={"ids": [N["rows"][0]["id"]]}, headers=X1).status_code == 200
assert c.get("/api/notes", headers=X1).json()["rows"][0]["read"]
c.post("/api/notes/read", json={"ids": [N2[0]["id"]]}, headers=X1)
assert not c.get("/api/notes", headers=X2).json()["rows"][0]["read"], "can't mark someone else's"
c.put("/api/me/lang", json={"lang": "mr"}, headers=X2)
assert "सर्वोत्तम" in c.get("/api/notes", headers=X2).json()["rows"][0]["title"]
# announcements from the admin
assert c.post("/api/admin/announce", json={"title": "Hi", "url": "#/home"}, headers=A).status_code == 400
assert c.post("/api/admin/announce", json={"title": "Holiday on Monday", "url": "https://example.com"}, headers=A).status_code == 400
assert c.post("/api/admin/announce", json={"title": "Holiday on Monday"}).status_code == 401
info = c.get("/api/admin/announce?grade=8", headers=A).json(); assert info["count"] >= 2
r = c.post("/api/admin/announce", json={"title": "New mock papers are up", "body": "Try them this week.", "grade": "8", "url": "#/tests"}, headers=A).json()
assert r["sent"] == info["count"], r
assert c.get("/api/notes", headers=X1).json()["rows"][0]["title"] == "New mock papers are up"
assert all(n["title"] != "New mock papers are up" for n in c.get("/api/notes", headers=H).json()["rows"]), "other classes don't get it"
assert c.get("/api/admin/announce", headers=A).json()["history"][0]["sent"] == r["sent"]
# scheduled: Kiran has push on (a test subscription), reminders at 7 pm, a 3-day streak up to yesterday
c.post("/api/push/subscribe", json={"endpoint": "https://fcm.googleapis.com/fcm/send/k1", "keys": {"p256dh": "x", "auth": "y"}}, headers=X1)
c.put("/api/me/reminders", json={"remind": True, "hour": 19}, headers=X1)
from app.db import db as _db
with _db() as cc:
    for k in (1, 2, 3): cc.run("insert into activity(student_id, day, secs) values(?,?,?)", (s1, (_d.today() - _td(days=k)).isoformat(), 600))
at = _dt.now(nt.IST).replace(hour=19, minute=5)
pushed.clear(); assert nt.daily_reminders(at) == 1; _wait_push()
assert pushed[0][0] == s1 and ("3" in pushed[0][1] or "day 4" in pushed[0][1]) and pushed[0][2].startswith("/?n=") and pushed[0][2].endswith("#/home") and pushed[0][3] == "study", pushed
assert nt.daily_reminders(at) == 0, "once a day"
pushed.clear(); assert nt.streak_alerts(at.replace(hour=21)) == 1; _wait_push()
assert "ends at midnight" in pushed[0][1] and nt.streak_alerts(at.replace(hour=21)) == 0, pushed
pushed.clear(); nt.notify([s1], "news", {"en": "Late news"}, {"en": ""}, "#/home", at=at.replace(hour=23)); time.sleep(0.3)
assert not pushed and c.get("/api/notes/count", headers=X1).json()["unread"] >= 1, "quiet hours: inbox only"
sun = (at - _td(days=(at.weekday() - 6) % 7)).replace(hour=18)
assert nt.weekly_summary(sun) >= 1 and nt.weekly_summary(sun) == 0
W = next(n for n in c.get("/api/notes", headers=X1).json()["rows"] if n["url"] == "#/progress"); assert W["body"].startswith("3 days studied · 30 min"), W
assert c.put("/api/admin/exam", json={"grade": "8", "date": (_dt.now(nt.IST).date() + _td(days=7)).isoformat()}, headers=A).status_code == 200
assert nt.exam_alerts(at.replace(hour=9)) >= 2 and nt.exam_alerts(at.replace(hour=9)) == 0
assert any(n["title"] == "7 days to the board exam" for n in c.get("/api/notes", headers=X1).json()["rows"])
nt.content_digest(at.replace(hour=10))   # first run only records what already exists
with _db() as cc: cc.run("insert into tests(grade, title_en, title_mr, published, created) values('8','Algebra quiz','बीजगणित चाचणी',1,?)", (time.time(),))
_dg = nt.content_digest(at.replace(hour=17)); assert _dg >= 2 and nt.content_digest(at.replace(hour=17)) == 0
D = c.get("/api/notes", headers=X1).json()["rows"][0]; assert (D["title"], D["body"], D["url"]) == ("New in your class ✨", "New test: Algebra quiz.", "#/tests"), D
assert c.get("/api/notes", headers=X2).json()["rows"][0]["body"] == "नवीन चाचणी: बीजगणित चाचणी."
c.put("/api/admin/exam", json={"grade": "8", "date": ""}, headers=A)
c.post("/api/push/unsubscribe", json={"endpoint": "https://fcm.googleapis.com/fcm/send/k1"}, headers=X1)

# --- security: payments off without keys, push services only, limits per visitor, headers, CSV ---
from app import auth as _auth
_auth.DEMO_PAY = False
try:
    assert c.get("/api/plans").json()["mode"] == "off"
    assert c.post("/api/checkout", json={"plan": "monthly"}, headers=X1).status_code == 503
    fake = "demo_" + uuid.uuid4().hex[:16]
    with _db() as cc: cc.run("insert into orders(id,student_id,plan,amount,created) values(?,?,?,?,?)", (fake, s1, "monthly", 19900, time.time()))
    assert c.post("/api/checkout/verify", json={"order_id": fake}, headers=X1).status_code == 400, "no free membership"
    assert not c.get("/api/me", headers=X1).json()["premium"]
finally:
    _auth.DEMO_PAY = True
for bad in ["http://fcm.googleapis.com/x", "https://evil.example/fcm.googleapis.com", "https://fcm.googleapis.com@evil.example/x",
            "https://fcm.googleapis.com:8443/x", "https://fcm.googleapis.com.evil.example/x", "https://169.254.169.254/x", "https://notify.windows.com.evil.example/x"]:
    assert c.post("/api/push/subscribe", json={"endpoint": bad, "keys": {}}, headers=X1).status_code == 400, bad
for good in ["https://updates.push.services.mozilla.com/wpush/v2/a", "https://web.push.apple.com/a", "https://wns2-par02p.notify.windows.com/w/?token=a"]:
    assert c.post("/api/push/subscribe", json={"endpoint": good, "keys": {}}, headers=X1).status_code == 200, good
for i in range(7): c.post("/api/push/subscribe", json={"endpoint": f"https://fcm.googleapis.com/fcm/send/dev{i}", "keys": {}}, headers=X1)
with _db() as cc:
    eps = [r["endpoint"] for r in cc.all("select endpoint from push_subs where student_id=?", (s1,))]
    assert len(eps) == 5 and "https://fcm.googleapis.com/fcm/send/dev6" in eps, eps
    cc.run("delete from push_subs where student_id=?", (s1,))
# sign-ups and wrong passwords are limited per visitor address; other addresses are unaffected
_auth.REGISTER_PER_HOUR, _auth.LOGIN_FAILS_PER_15MIN = 2, 3
try:
    ipa, ipb = {"True-Client-IP": "203.0.113.7"}, {"True-Client-IP": "203.0.113.8"}
    reg = lambda h: c.post("/api/auth/register", json={**base, "email": f"lim.{uuid.uuid4().hex[:8]}@example.com"}, headers=h).status_code
    assert [reg(ipa), reg(ipa), reg(ipa)] == [200, 200, 429] and reg(ipb) == 200
    bad = lambda h: c.post("/api/auth/login", json={"email": f"x{uuid.uuid4().hex[:6]}@example.com", "password": "wrong-pass1"}, headers=h).status_code
    assert [bad(ipa), bad(ipa), bad(ipa), bad(ipa)] == [400, 400, 400, 429] and bad(ipb) == 400
    assert c.post("/api/auth/login", json={"email": email, "password": "mangoes2026"}, headers=ipa).status_code == 429
finally:
    _auth.REGISTER_PER_HOUR, _auth.LOGIN_FAILS_PER_15MIN = 40, 40
# wrong passwords lock an account only from the guessing address; the owner can still sign in elsewhere
ipc, ipd = {"True-Client-IP": "203.0.113.20"}, {"True-Client-IP": "203.0.113.21"}
em2 = f"lock.{uuid.uuid4().hex[:6]}@example.com"; c.post("/api/auth/register", json={**base, "email": em2, "password": "mangoes2026"}, headers=ipd)
lk = [c.post("/api/auth/login", json={"email": em2, "password": "wrong-pass1"}, headers=ipc).status_code for _ in range(9)]
assert lk == [400] * 8 + [429], lk
assert c.post("/api/auth/login", json={"email": em2, "password": "mangoes2026"}, headers=ipd).status_code == 200
# signing out ends that sign-in on the server; other devices stay signed in
t_a = c.post("/api/auth/login", json={"email": em2, "password": "mangoes2026"}, headers=ipd).json()["token"]
t_b = c.post("/api/auth/login", json={"email": em2, "password": "mangoes2026"}, headers=ipd).json()["token"]
assert c.get("/api/me", headers={"Authorization": f"Bearer {t_a}"}).status_code == 200
assert c.post("/api/auth/logout", headers={"Authorization": f"Bearer {t_a}"}).json()["ok"]
assert c.get("/api/me", headers={"Authorization": f"Bearer {t_a}"}).status_code == 401, "signed-out token no longer works"
assert c.get("/api/me", headers={"Authorization": f"Bearer {t_b}"}).status_code == 200
assert c.post("/api/auth/logout", headers={"Authorization": "Bearer junk"}).status_code == 200
assert c.get("/api/ip", headers={"True-Client-IP": "203.0.113.9"}).json()["ip"] == "203.0.113.9"
assert c.get("/api/ip", headers={"X-Forwarded-For": "1.1.1.1, 198.51.100.4"}).json()["ip"] == "198.51.100.4", "a faked first entry is ignored"
# wrong admin passwords lock out only the guessing address
ipg = {"True-Client-IP": "203.0.113.66"}
codes = [c.get("/api/admin/overview", headers={**ipg, "X-Admin-Token": f"guess{i}"}).status_code for i in range(11)]
assert codes[:10] == [401] * 10 and codes[10] == 429, codes
assert c.get("/api/admin/overview", headers={**ipg, **A}).status_code == 429
assert c.get("/api/admin/overview", headers={"True-Client-IP": "203.0.113.67", **A}).status_code == 200
# the AI has a daily cap for the whole app
_auth._calls.clear(); _cap = _auth.AI_DAY_CAP; _auth.AI_DAY_CAP = 2
try:
    _auth.ai_quota(1); _auth.ai_quota(2)
    try: _auth.ai_quota(3); raise AssertionError("cap not applied")
    except HTTPException as e: assert e.status_code == 429
finally:
    _auth.AI_DAY_CAP = _cap; _auth._calls.clear()
# browser safety headers
hp = c.get("/"); assert "frame-ancestors 'none'" in hp.headers["content-security-policy"] and hp.headers["x-frame-options"] == "DENY"
assert c.get("/api/health").headers["x-content-type-options"] == "nosniff" and "content-security-policy" not in c.get("/api/health").headers
# CSV export: a name starting with = is not run as a formula
c.put("/api/me", json={"name": "=HYPERLINK(1)", "school": "@SUM(A1)", "lang": "en"}, headers=X2)
csvt = c.get("/api/admin/students.csv", headers=A).text
assert "'=HYPERLINK(1)" in csvt and "'@SUM(A1)" in csvt, "formula cells are neutralised"

# --- parental consent: nothing works until a parent agrees; then deleting the account erases everything ---
from app import consent as cs
ipk = {"True-Client-IP": "203.0.113.90"}
rk = raw.post("/api/auth/register", json={**base, "email": f"kid.{uuid.uuid4().hex[:6]}@example.com", "grade": "10"}, headers=ipk).json()
HK = {"Authorization": f"Bearer {rk['token']}"}; sk = rk["user"]["id"]
assert rk["user"]["consent"] is False
assert raw.get("/api/me", headers=HK).status_code == 200, "the consent screen can load the profile"
for path in ("/api/tree", "/api/stats", "/api/notes", "/api/community?grade=10", "/api/tests"):
    assert raw.get(path, headers=HK).status_code == 403, path
assert raw.post("/api/push/subscribe", json={"endpoint": "https://fcm.googleapis.com/fcm/send/kid", "keys": {}}, headers=HK).status_code == 403
nt.notify([sk], "news", {"en": "x"}, {"en": "y"}, push=False)
with _db() as cc: assert not cc.val("select count(*) n from notes where student_id=?", (sk,)), "no notifications before consent"
st = raw.get("/api/consent", headers=HK).json(); assert st == {"done": False, "mode": "screen", "pending": None}, st
P = {"parent_name": "Sunita Patil", "relation": "mother", "phone": "+91 98765 43210", "agree": True}
assert raw.post("/api/consent/screen", json={**P, "agree": False}, headers=HK).status_code == 400
assert raw.post("/api/consent/screen", json={**P, "phone": "12345"}, headers=HK).status_code == 400
assert raw.post("/api/consent/screen", json={**P, "relation": "friend"}, headers=HK).status_code == 400
assert raw.post("/api/consent/email", json={"parent_name": "S P", "relation": "mother", "email": "p@example.com"}, headers=HK).status_code == 400, "email not set up"
# by email, once an email service is set up
sent = []
cs.MAIL_KEY, cs.MAIL_FROM = "test-key", "hello@example.com"; _send = cs.send_mail
cs.send_mail = lambda to, subj, html, text: sent.append((to, subj, html, text))
try:
    assert raw.post("/api/consent/screen", json=P, headers=HK).status_code == 400, "screen consent is off when email works"
    E = {"parent_name": "Sunita <b>Patil</b>", "relation": "mother", "email": "Parent.Kid@Example.com"}
    assert raw.post("/api/consent/email", json={**E, "email": rk["user"]["email"]}, headers=HK).status_code == 400, "not the child's own email"
    r = raw.post("/api/consent/email", json=E, headers=HK).json(); assert r["to"] == "pa***@example.com", r
    to, subj, html, text = sent[-1]; assert to == "parent.kid@example.com" and "<b>Patil</b>" not in html
    tok = text.split("/parent.html#")[1].split()[0]
    assert raw.get("/api/consent", headers=HK).json()["pending"]["to"] == "pa***@example.com"
    assert raw.post("/api/consent/link/info", json={"t": "nope"}).status_code == 404
    li = raw.post("/api/consent/link/info", json={"t": tok}).json(); assert li["child"] == base["name"] and not li["approved"]
    assert raw.get("/api/tree", headers=HK).status_code == 403, "still waiting"
    assert raw.post("/api/consent/link/approve", json={"t": tok}).json()["ok"]
    assert raw.get("/api/me", headers=HK).json()["consent"] and raw.get("/api/tree", headers=HK).status_code == 200
    assert raw.post("/api/consent/link/info", json={"t": tok}).json()["approved"]
    with _db() as cc: cc.run("update consents set created=? where student_id=? and method='email'", (time.time() - 6 * 60, sk))
    assert raw.post("/api/consent/link/info", json={"t": tok}).status_code == 404, "approval links last 5 minutes"
    for _ in range(9): raw.post("/api/consent/email", json=E, headers=HK)
    assert raw.post("/api/consent/email", json=E, headers=HK).status_code == 429, "10 emails a day"
finally:
    cs.MAIL_KEY, cs.MAIL_FROM, cs.send_mail = "", "", _send
cons = raw.get(f"/api/admin/students/{sk}", headers=A).json(); assert cons["student"]["consent_at"] and cons["consents"][0]["method"] == "email"
# the admin can record consent given on paper
rp = raw.post("/api/auth/register", json={**base, "email": f"kid2.{uuid.uuid4().hex[:6]}@example.com"}, headers=ipk).json()
assert raw.post(f"/api/admin/students/{rp['user']['id']}/consent", json={"parent_name": "R K", "relation": "father", "note": "School file"}, headers=A).json()["ok"]
assert raw.get("/api/tree", headers={"Authorization": f"Bearer {rp['token']}"}).status_code == 200
# deleting an account: password needed; photos, doubts, answers, progress go; payments stay without the student
from PIL import Image as _Im
_b = io.BytesIO(); _Im.new("RGB", (40, 40), "red").save(_b, "JPEG")
ph = raw.post("/api/community/photo", files={"photo": ("a.jpg", _b.getvalue(), "image/jpeg")}, headers=HK).json()["name"]
dk = raw.post("/api/community", json={"title": "How do magnets work in motors?", "photo": ph}, headers=HK)
assert dk.status_code == 200, dk.text
o = raw.post("/api/checkout", json={"plan": "monthly"}, headers=HK).json(); raw.post("/api/checkout/verify", json={"order_id": o["order_id"]}, headers=HK)
assert (cm.MEDIA / ph).exists()
assert raw.post("/api/me/delete", json={"password": "wrong-pass1"}, headers=HK).status_code == 400
assert raw.post("/api/me/delete", json={"password": "mangoes2026"}, headers=HK).json()["ok"]
assert raw.get("/api/me", headers=HK).status_code == 401 and not (cm.MEDIA / ph).exists()
with _db() as cc:
    for tb in ("doubts", "consents", "progress", "notes", "photos"): assert not cc.val(f"select count(*) n from {tb} where student_id=?", (sk,)), tb
    assert cc.one("select student_id from orders where id=?", (o["order_id"],))["student_id"] is None, "order kept, anonymous"
assert raw.post("/api/auth/login", json={"email": rk["user"]["email"], "password": "mangoes2026"}, headers=ipk).status_code == 400
assert raw.delete(f"/api/admin/students/{rp['user']['id']}", headers=A).json()["ok"]
assert raw.delete(f"/api/admin/students/{rp['user']['id']}", headers=A).status_code == 404
assert raw.get("/parent.html").status_code == 200 and raw.get("/consent.js").status_code == 200

# --- protected (DRM) videos through VdoCipher, with a fake VdoCipher ---
from app import drm as dr
assert c.get("/api/admin/drm", headers=A).json()["on"] is False
assert c.post("/api/admin/drm/upload", json={"topic_id": tid, "lang": "all"}, headers=A).status_code == 400
calls, status, removed = [], {"v": "Queued"}, []
VID = "0123456789abcdef0123456789abcdef"
def fake_vdo(method, path, body=None, query=None):
    calls.append((method, path, body, query))
    if method == "PUT" and path == "/videos":
        return {"videoId": VID if not any(x[1] == "/videos" and x[0] == "PUT" for x in calls[:-1]) else VID[::-1],
                "clientPayload": {"uploadLink": "https://bucket.s3.amazonaws.com", "policy": "p", "key": "k"}}
    if method == "GET" and path.startswith("/videos/"):
        if path.endswith("ffff"): raise HTTPException(404, "nope")
        return {"id": path.split("/")[-1], "status": status["v"]}
    if method == "POST" and path.endswith("/otp"): return {"otp": "OTP1", "playbackInfo": "PB1"}
    return {}
_vdo, _rl = dr.vdo, dr.remove_later
dr.SECRET, dr.vdo, dr.remove_later = "test-secret", fake_vdo, lambda ids: removed.extend(i for i in ids if i)
dr._ready.clear()
try:
    up = c.post("/api/admin/drm/upload", json={"topic_id": tid, "lang": "all", "filename": "a.mp4"}, headers=A).json()
    assert up["video_id"] == VID and up["upload"]["uploadLink"].endswith("amazonaws.com") and "topic" in calls[-1][3]["title"]
    assert c.post("/api/admin/drm/attach", json={"topic_id": tid, "lang": "all", "video_id": "zz"}, headers=A).status_code == 400
    assert c.post("/api/admin/drm/attach", json={"topic_id": tid, "lang": "all", "video_id": "abcdef0123456789ffff"}, headers=A).status_code == 404
    assert c.post("/api/admin/drm/attach", json={"topic_id": 999999, "lang": "all", "video_id": VID}, headers=A).status_code == 404
    at = c.post("/api/admin/drm/attach", json={"topic_id": tid, "lang": "all", "video_id": VID}, headers=A).json()
    assert at["ok"] and at["video_url"] is None
    assert c.get("/api/admin/drm", headers=A).json()["protected"] >= 1
    rd = c.post("/api/auth/register", json={**base, "email": f"drm.{uuid.uuid4().hex[:6]}@example.com", "name": "Meera O'Neil", "grade": "10"}).json()
    HD = {"Authorization": f"Bearer {rd['token']}"}
    ls = c.get(f"/api/topics/{tid}", headers=HD).json()["lessons"]; lv = [l for l in ls if l["lang"] == "all"][0]
    assert lv["video_url"] == f"vdo:{lv['id']}", lv
    assert c.post(f"/api/lessons/{lv['id']}/play", headers=HD).status_code == 409, "still being prepared"
    status["v"] = "ready"
    pl = c.post(f"/api/lessons/{lv['id']}/play", headers=HD).json(); assert pl == {"otp": "OTP1", "playbackInfo": "PB1"}
    ob = calls[-1][2]; ann = _json.loads(ob["annotate"])[0]
    assert ob["ttl"] == 300 and ob["whitelisthref"] == "conceptlab.example" and "Meera ONeil" in ann["text"] and rd["user"]["email"] in ann["text"]
    assert c.post(f"/api/lessons/{lv['id']}/play").status_code == 401
    r9d = c.post("/api/auth/register", json={**base, "email": f"drm9.{uuid.uuid4().hex[:6]}@example.com", "grade": "9"}).json()
    assert c.post(f"/api/lessons/{lv['id']}/play", headers={"Authorization": f"Bearer {r9d['token']}"}).status_code == 403, "other class"
    assert c.get(f"/api/offline/{tid}", headers=HD).status_code == 400, "protected videos can't be saved offline"
    # a locked chapter's protected video needs membership
    subj = c.get("/api/tree", headers=HD).json()[0]["id"]
    ch9 = c.post(f"/api/admin/subjects/{subj}/chapters", json={"number": 99, "title_en": "Locked ch"}, headers=A).json()["id"]
    tp9 = c.post(f"/api/admin/chapters/{ch9}/topics", json={"title_en": "Locked topic"}, headers=A).json()["id"]
    up2 = c.post("/api/admin/drm/upload", json={"topic_id": tp9, "lang": "all"}, headers=A).json()
    c.post("/api/admin/drm/attach", json={"topic_id": tp9, "lang": "all", "video_id": up2["video_id"]}, headers=A)
    with _db() as cc: lid9 = cc.val("select id from lessons where topic_id=?", (tp9,))
    assert c.post(f"/api/lessons/{lid9}/play", headers=HD).status_code == 403
    # replacing a protected video deletes the old one at VdoCipher; so does deleting the topic
    removed.clear()
    vf = ("v.mp4", io.BytesIO(b"\x00\x00\x00\x18ftypmp42"), "video/mp4")
    assert c.post(f"/api/topics/{tid}/lessons", data={"lang": "all"}, files={"video": vf}, headers=A).status_code == 200
    assert removed == [VID], removed
    assert c.delete(f"/api/admin/chapters/{ch9}", headers=A).status_code == 200 and removed[-1] == up2["video_id"]
finally:
    dr.SECRET, dr.vdo, dr.remove_later = "", _vdo, _rl
hp = c.get("/").headers["content-security-policy"]
assert "frame-src https://*.razorpay.com https://player.vdocipher.com" in hp and "https://*.amazonaws.com" in hp
assert c.get("/drm.js").status_code == 200

# --- forgot password: a one-hour link by email; the same answer whether or not the account exists ---
from app import consent as cs2
fp = _Client(app); fe = f"forgot{uuid.uuid4().hex[:6]}@example.com"
fr = fp.post("/api/auth/register", json={"name": "Forgot Me", "email": fe, "password": "oldpass123", "school": "Test School", "grade": "10", "board": "Maharashtra SSC", "lang": "en"}).json()

assert "token" in fr, fr
assert raw.post("/api/auth/forgot", json={"email": fe}).json() == {"ok": True, "mail": False}, "no email service: ask the admin"
mails = []; _k, _f, _sm = cs2.MAIL_KEY, cs2.MAIL_FROM, cs2.send_mail
cs2.MAIL_KEY, cs2.MAIL_FROM = "k", "hello@example.com"; cs2.send_mail = lambda to, subj, html, text: mails.append((to, text))
try:
    assert raw.post("/api/auth/forgot", json={"email": "nobody-here@example.com"}).json() == {"ok": True, "mail": True}
    assert raw.post("/api/auth/forgot", json={"email": fe.upper()}).json() == {"ok": True, "mail": True}
    for _ in range(50):
        if mails: break
        time.sleep(0.05)
    assert len(mails) == 1 and mails[0][0] == fe, mails
    link = re.search(r"https://conceptlab\.example/#/reset/(\S+)", mails[0][1]); assert link, mails[0][1]
    tok_r = link.group(1)
    with _db() as cc: left = cc.val("select exp from password_resets where token=?", (hashlib.sha256(tok_r.encode()).hexdigest(),)) - time.time()
    assert 290 < left <= 300, "reset links last 5 minutes"
    assert raw.post("/api/auth/reset", json={"token": "wrong", "password": "newpass123"}).status_code == 400
    assert raw.post("/api/auth/reset", json={"token": tok_r, "password": "short"}).status_code == 400
    rr = raw.post("/api/auth/reset", json={"token": tok_r, "password": "newpass123"}); assert rr.status_code == 200, rr.text
    assert rr.json() == {"ok": True, "email": fe}
    assert raw.post("/api/auth/reset", json={"token": tok_r, "password": "another123"}).status_code == 400, "a link works once"
    assert raw.get("/api/me", headers={"Authorization": "Bearer " + fr["token"]}).status_code == 401, "other devices signed out"
    assert raw.post("/api/auth/login", json={"email": fe, "password": "newpass123"}).status_code == 200
    for _ in range(3): raw.post("/api/auth/forgot", json={"email": fe})
    assert raw.post("/api/auth/forgot", json={"email": fe}).status_code == 429, "a few links an hour per email"
finally:
    cs2.MAIL_KEY, cs2.MAIL_FROM, cs2.send_mail = _k, _f, _sm
assert c.get("/api/admin/overview", headers=A).json()["mail"] is False
si = raw.get("/api/site").json(); assert set(si) >= {"name", "email", "grievance", "updated", "mail"}
assert raw.get("/legal.html").status_code == 200 and raw.get("/account.js?v=3").status_code == 200

# --- uploaded files are copied to cloud storage and come back if the server's disk loses them (fake bucket) ---
from app import store as stg, limits as lim
assert c.get("/api/admin/overview", headers=A).json()["storage"] is False
bucket, fail = {}, {"put": False}
def _bput(path, key):
    if fail["put"]: raise OSError("storage down")
    bucket[key] = path.read_bytes()
def _bget(key, path):
    if key not in bucket: raise OSError("404 Not Found")
    path.write_bytes(bucket[key])
saved_cfg = (stg.ENDPOINT, stg.BUCKET, stg.KEY_ID, stg.SECRET, stg._put, stg._get, stg._delete, stg._keys)
stg.ENDPOINT, stg.BUCKET, stg.KEY_ID, stg.SECRET = "https://acct.r2.example", "b", "k", "s"
stg._put, stg._get, stg._delete, stg._keys = _bput, _bget, (lambda keys: [bucket.pop(k, None) for k in keys]), (lambda: set(bucket))
try:
    assert c.get("/api/admin/overview", headers=A).json()["storage"] is True
    voice = b"ID3voice-bytes" * 50
    up = c.post(f"/api/topics/{tid}/lessons", data={"lang": "en"}, files={"audio": ("v.mp3", io.BytesIO(voice), "audio/mpeg")}, headers=A).json()
    name = up["audio_url"].split("/media/")[1].split("?")[0]
    assert bucket["media/" + name] == voice, "copied to storage"
    (stg.MEDIA / name).unlink()                                   # the server's disk lost it
    got = c.get(up["audio_url"]); assert got.status_code == 200 and got.content == voice, "fetched back from storage"
    assert (stg.MEDIA / name).is_file()
    extra = stg.MEDIA / (uuid.uuid4().hex + ".pdf"); extra.write_bytes(b"%PDF old")
    assert stg.backup_existing() >= 1 and "media/" + extra.name in bucket, "files from before storage are copied"
    fail["put"] = True
    r = c.post(f"/api/topics/{tid}/lessons", data={"lang": "mr"}, files={"audio": ("m.mp3", io.BytesIO(b"ID3x"), "audio/mpeg")}, headers=A)
    assert r.status_code == 502, r.text
    fail["put"] = False
    with _db() as cc: lid_en = cc.val("select id from lessons where topic_id=? and lang='en'", (tid,))
    assert c.delete(f"/api/lessons/{lid_en}", headers=A).json()["ok"]
    for _ in range(50):
        if "media/" + name not in bucket: break
        time.sleep(0.05)
    assert "media/" + name not in bucket and not (stg.MEDIA / name).exists(), "deleted from disk and storage"
    missing = c.get(f"/media/{uuid.uuid4().hex}.mp3?e=1&s=x"); assert missing.status_code == 403
finally:
    stg.ENDPOINT, stg.BUCKET, stg.KEY_ID, stg.SECRET, stg._put, stg._get, stg._delete, stg._keys = saved_cfg
# the visitor-address header is only trusted when CLIENT_IP_HEADER names it
_ih = lim.IP_HEADER; lim.IP_HEADER = ""
try:
    assert c.get("/api/ip", headers={"True-Client-IP": "6.6.6.6", "X-Forwarded-For": "1.1.1.1, 198.51.100.7"}).json()["ip"] == "198.51.100.7"
finally:
    lim.IP_HEADER = _ih

# --- pages and installable-app files ---
assert c.get("/").status_code == 200 and c.get("/admin.html").status_code == 200
for f in ("/manifest.json", "/sw.js", "/offline.html", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/maskable-512.png", "/icons/apple-touch-icon.png"):
    assert c.get(f).status_code == 200, f
print("smoke test passed")
