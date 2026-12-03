"""End-to-end smoke test: health, content tree, OTP login (dev mode), stats, pages."""
import os, sys, tempfile
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
os.environ.pop("SMTP_HOST", None)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fastapi.testclient import TestClient
from app.main import app

c = TestClient(app)
assert c.get("/api/health").json() == {"ok": True}
assert len(c.get("/api/tree").json()) == 3, "demo content should load"
code = c.post("/api/auth/request-otp", json={"email": "student@example.com"}).json()["dev_code"]
tok = c.post("/api/auth/verify-otp", json={"email": "student@example.com", "code": code}).json()["token"]
h = {"Authorization": f"Bearer {tok}"}
assert c.get("/api/stats", headers=h).json()["total"] == 12
assert c.get("/").status_code == 200 and c.get("/admin.html").status_code == 200
# installable app (PWA) files
for f in ("/manifest.json", "/sw.js", "/offline.html", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/maskable-512.png", "/icons/apple-touch-icon.png"):
    assert c.get(f).status_code == 200, f
assert c.get("/manifest.json").json()["display"] == "standalone"
print("smoke test passed")
