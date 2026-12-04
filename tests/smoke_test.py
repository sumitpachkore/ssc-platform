"""End-to-end smoke test. Runs on SQLite by default, or on Postgres when DATABASE_URL is set
(CI runs both). Covers: sign-up with profile, sign-in, profile edit, password change,
progress, the admin API (overview, students, CSV, edit, disable, reset) and the PWA files."""
import os, sys, tempfile, uuid
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
os.environ["ADMIN_TOKEN"] = "test-admin-token"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fastapi.testclient import TestClient
from app.main import app

c = TestClient(app)
A = {"X-Admin-Token": "test-admin-token"}
h = c.get("/api/health").json(); assert h["ok"], h
print("database:", h["db"])
assert len(c.get("/api/tree").json()) >= 3, "demo content should load"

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

# --- profile edit is stored ---
r = c.put("/api/me", json={"name": "Riya S. Patil", "school": "New English School", "grade": "9", "lang": "mr"}, headers=H); assert r.status_code == 200, r.text
me = c.get("/api/me", headers=H).json()
assert (me["name"], me["school"], me["grade"], me["lang"]) == ("Riya S. Patil", "New English School", "9", "mr"), me
assert c.put("/api/me/lang", json={"lang": "en"}, headers=H).json()["lang"] == "en"

# --- progress and stats ---
tid = c.get("/api/tree").json()[0]["chapters"][0]["topics"][0]["id"]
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
lst = c.get("/api/admin/students", params={"q": "riya", "grade": "9"}, headers=A).json()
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
assert len(c.get("/api/admin/content", headers=A).json()) >= 3

# --- pages and installable-app files ---
assert c.get("/").status_code == 200 and c.get("/admin.html").status_code == 200
for f in ("/manifest.json", "/sw.js", "/offline.html", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/maskable-512.png", "/icons/apple-touch-icon.png"):
    assert c.get(f).status_code == 200, f
print("smoke test passed")
