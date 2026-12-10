"""Uploaded files (voice recordings, subtitles, notes, past papers, doubt photos, unprotected videos).

Every file is written to this server's disk (DATA_DIR/media). When S3-compatible storage is set up, each file is
also copied there, so nothing is lost when the server moves, restarts on a host with a temporary disk, or the disk is
wiped. A file missing on disk is fetched back from storage the first time someone opens it.

Free choice: Cloudflare R2 (10 GB stored free, no charge for downloads). Any S3-compatible storage works
(Backblaze B2, Supabase Storage, MinIO, AWS S3). Settings:
  S3_ENDPOINT           e.g. https://<account id>.r2.cloudflarestorage.com
  S3_BUCKET             the bucket's name
  S3_ACCESS_KEY_ID, S3_SECRET_ACCESS_KEY
  S3_REGION             "auto" for R2 (the default)
"""
import os, re, uuid, threading
from pathlib import Path
from .db import DATA

MEDIA = DATA / "media"
MEDIA.mkdir(parents=True, exist_ok=True)
NAME = re.compile(r"^[0-9a-f]{32}\.[a-z0-9]{2,5}$")
ENDPOINT, BUCKET = os.getenv("S3_ENDPOINT", "").strip(), os.getenv("S3_BUCKET", "").strip()
KEY_ID, SECRET = os.getenv("S3_ACCESS_KEY_ID", "").strip(), os.getenv("S3_SECRET_ACCESS_KEY", "").strip()
REGION = os.getenv("S3_REGION", "auto").strip() or "auto"
PREFIX = "media/"
_client = None

def on() -> bool: return bool(ENDPOINT and BUCKET and KEY_ID and SECRET)

def _s3():
    global _client
    if _client is None:
        import boto3
        from botocore.config import Config
        _client = boto3.client("s3", endpoint_url=ENDPOINT, aws_access_key_id=KEY_ID, aws_secret_access_key=SECRET,
                               region_name=REGION, config=Config(signature_version="s3v4", retries={"max_attempts": 3}))
    return _client

# the four storage operations (tests replace these)
def _put(path: Path, key: str): _s3().upload_file(str(path), BUCKET, key)
def _get(key: str, path: Path): _s3().download_file(BUCKET, key, str(path))
def _delete(keys: list): _s3().delete_objects(Bucket=BUCKET, Delete={"Objects": [{"Key": k} for k in keys], "Quiet": True})
def _keys() -> set:
    out = set()
    for page in _s3().get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=PREFIX):
        out |= {o["Key"] for o in page.get("Contents", [])}
    return out

def saved(name: str):
    """A new file was written to disk: copy it to storage before telling the admin or student it worked."""
    if not on() or not NAME.match(name): return
    try: _put(MEDIA / name, PREFIX + name)
    except Exception as e:
        print("[store] upload failed", name, e)
        from fastapi import HTTPException
        (MEDIA / name).unlink(missing_ok=True)
        raise HTTPException(502, "The file couldn't be saved to storage. Try again in a minute.")

def removed(names):
    """Delete files from disk now, and from storage in the background."""
    names = [n for n in names if n and NAME.match(n)]
    for n in names: (MEDIA / n).unlink(missing_ok=True)
    if not names or not on(): return
    def go():
        for k in range(0, len(names), 1000):
            try: _delete([PREFIX + n for n in names[k:k + 1000]])
            except Exception as e: print("[store] delete failed", e)
    threading.Thread(target=go, daemon=True).start()

def local(name: str) -> Path | None:
    """The file on this server's disk, fetched back from storage if the disk lost it."""
    if not NAME.match(name): return None
    p = MEDIA / name
    if p.is_file(): return p
    if not on(): return None
    tmp = MEDIA / f".{uuid.uuid4().hex}.part"
    try:
        _get(PREFIX + name, tmp); os.replace(tmp, p); return p
    except Exception as e:
        tmp.unlink(missing_ok=True)
        if "404" not in str(e) and "Not Found" not in str(e): print("[store] fetch failed", name, e)
        return None

def backup_existing() -> int:
    """Copy files that are only on disk (uploaded before storage was set up) to storage. Returns how many."""
    if not on(): return 0
    have, n = _keys(), 0
    for p in MEDIA.iterdir():
        if p.is_file() and NAME.match(p.name) and PREFIX + p.name not in have:
            try: _put(p, PREFIX + p.name); n += 1
            except Exception as e: print("[store] backup failed", p.name, e)
    return n

def start_backup():
    if on(): threading.Thread(target=lambda: print("[store] copied", backup_existing(), "existing files to storage"), daemon=True).start()
