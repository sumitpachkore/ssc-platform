"""Simple in-memory limits per visitor (the app runs as one server process).

The visitor's address: the last X-Forwarded-For entry, which the reverse proxy in front of the app (Caddy, nginx, the
host's load balancer) adds; earlier entries can be faked by visitors. Behind Cloudflare, set CLIENT_IP_HEADER to
cf-connecting-ip (Cloudflare sets it and visitors can't fake it). Never set it when nothing in front sets that header.
Limits are generous on purpose: a whole school lab can share one address.
"""
import os, time, threading
from fastapi import Request, HTTPException

IP_HEADER = os.getenv("CLIENT_IP_HEADER", "").strip().lower()

_hits: dict = {}
_lock = threading.Lock()

def client_ip(request: Request) -> str:
    h = request.headers
    ip = h.get(IP_HEADER, "").strip() if IP_HEADER else ""
    if not ip:
        xff = [x.strip() for x in h.get("x-forwarded-for", "").split(",") if x.strip()]
        ip = xff[-1] if xff else ""
    return (ip or (request.client.host if request.client else "") or "unknown")[:64]

def _recent(key, window: float) -> list:
    t = time.time(); v = [x for x in _hits.get(key, []) if t - x < window]
    if v: _hits[key] = v
    else: _hits.pop(key, None)
    return v

def check(bucket: str, who: str, limit: int, window: float, message: str):
    """Refuse when `who` has already been counted `limit` times in the last `window` seconds."""
    with _lock:
        if len(_recent((bucket, who), window)) >= limit: raise HTTPException(429, message)

def count(bucket: str, who: str):
    with _lock:
        _hits.setdefault((bucket, who), []).append(time.time())
        if len(_hits) > 20000:   # forget visitors who went quiet over an hour ago
            t = time.time()
            for k in [k for k, v in _hits.items() if not v or t - v[-1] > 3600]: _hits.pop(k, None)
