"""Protected (DRM) lesson videos through VdoCipher.

With VDOCIPHER_API_SECRET set on the server, the admin's video uploads go straight from the browser to VdoCipher,
which encrypts them. Students then play them in VdoCipher's player; on Android phones and iPhones screen recording
and screen sharing show a black screen, like Netflix. Each play needs a short-lived pass (OTP) that only a student
allowed to open the lesson gets, and their name and email move across the video as a watermark.

A lesson's `video` column holds "vdo:<VdoCipher video id>" for a protected video (a file name otherwise).
Voice recordings, subtitles and notes stay on this server.
"""
import os, json, threading, urllib.request, urllib.parse, urllib.error
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from .db import db
from .auth import student_req, load_topic, topic_grade
from .adminauth import admin

router = APIRouter(prefix="/api")
admin_router = APIRouter(prefix="/api/admin", dependencies=[Depends(admin)])

SECRET = os.getenv("VDOCIPHER_API_SECRET", "").strip()
API = "https://dev.vdocipher.com/api"
SITE = os.getenv("SITE_URL", "https://ssc-platform-84v6.onrender.com").rstrip("/")
PASS_SECONDS = 300          # a play pass must be used within 5 minutes
PREFIX = "vdo:"
_ready: set = set()         # videos already seen as ready (saves asking VdoCipher every time)

def on() -> bool: return bool(SECRET)

def vdo(method: str, path: str, body: dict | None = None, query: dict | None = None) -> dict:
    url = API + path + ("?" + urllib.parse.urlencode(query) if query else "")
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Apisecret {SECRET}", "Accept": "application/json",
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        print("[vdocipher]", method, path, e.code, e.read()[:300])
        raise HTTPException(404 if e.code == 404 else 502, "The video couldn't be loaded right now. Please try again in a few minutes.")
    except OSError as e:
        print("[vdocipher]", method, path, e)
        raise HTTPException(502, "The video service can't be reached. Try again in a minute.")

def vid_of(value: str | None) -> str | None:
    return value[len(PREFIX):] if value and value.startswith(PREFIX) else None

def remove_later(ids: list):
    """Delete videos at VdoCipher (they go to its trash for 7 days), without making the admin wait."""
    ids = [i for i in ids if i]
    if not ids or not on(): return
    def go():
        for k in range(0, len(ids), 100):
            try: vdo("DELETE", "/videos", query={"videos": ",".join(ids[k:k + 100])})
            except Exception as e: print("[vdocipher delete]", e)
    threading.Thread(target=go, daemon=True).start()

def ready(video_id: str) -> bool:
    if video_id in _ready: return True
    if vdo("GET", f"/videos/{video_id}").get("status") == "ready":
        _ready.add(video_id); return True
    return False

# ---------- admin ----------
@admin_router.get("/drm")
def drm_status():
    with db() as c:
        protected = c.val("select count(*) n from lessons where video like ?", (PREFIX + "%",))
        local = c.val("select count(*) n from lessons where video is not null", ()) - protected
    return {"on": on(), "local": local, "protected": protected}

class UploadIn(BaseModel): topic_id: int; lang: str; filename: str = ""

@admin_router.post("/drm/upload")
def drm_upload(b: UploadIn):
    """Upload permission for one video: the admin's browser sends the file straight to VdoCipher's storage."""
    if not on(): raise HTTPException(400, "Protected video isn't set up (VDOCIPHER_API_SECRET)")
    if b.lang not in ("en", "mr", "all"): raise HTTPException(400, "lang must be en, mr or all")
    with db() as c:
        g = topic_grade(c, b.topic_id)
        if g is None: raise HTTPException(404, "Topic not found")
        title = c.val("select title_en from topics where id=?", (b.topic_id,)) or "Lesson"
    r = vdo("PUT", "/videos", query={"title": f"Std {g} · {title} · {b.lang} (topic {b.topic_id})"[:200]})
    p = r.get("clientPayload") or {}
    if not r.get("videoId") or not p.get("uploadLink"): raise HTTPException(502, "The video service didn't give upload details")
    return {"video_id": r["videoId"], "upload": p}

# ---------- students ----------
@router.post("/lessons/{lid}/play")
def play(lid: int, s=Depends(student_req)):
    """A one-time pass to play a protected lesson video, for a student allowed to open the lesson."""
    with db() as c:
        l = c.one("select topic_id, video from lessons where id=?", (lid,))
        if not l: raise HTTPException(404, "Lesson not found")
        t = load_topic(c, l["topic_id"], s)
    if t["locked"]: raise HTTPException(403, "This chapter is part of the membership")
    v = vid_of(l["video"])
    if not v: raise HTTPException(400, "This lesson's video isn't protected")
    if not on(): raise HTTPException(503, "Lesson videos are unavailable right now")
    if not ready(v): raise HTTPException(409, "This video is still being prepared. Try again in a few minutes.")
    mark = f"{s['name']} · {s['email']}".replace("'", "").replace('"', "")[:80]
    annotate = [{"type": "rtext", "text": mark, "alpha": "0.55", "color": "0xFFFFFF", "size": "13", "interval": "5000"}]
    body = {"ttl": PASS_SECONDS, "annotate": json.dumps(annotate)}
    host = urllib.parse.urlsplit(SITE).hostname or ""
    if host and host not in ("localhost", "127.0.0.1"): body["whitelisthref"] = host
    r = vdo("POST", f"/videos/{v}/otp", body)
    if not r.get("otp") or not r.get("playbackInfo"): raise HTTPException(502, "The video service didn't give a play pass")
    return {"otp": r["otp"], "playbackInfo": r["playbackInfo"]}
