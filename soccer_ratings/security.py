from __future__ import annotations

import hashlib
import hmac
import os
import time
from collections import deque

from fastapi import HTTPException, Request

ADMIN_TOKEN_ENV = "ADMIN_TOKEN"
ADMIN_SESSION_COOKIE = "admin_session"

# Endpoints that trigger scrapes or DB writes get a much stricter budget
# than ordinary page/fragment reads.
EXPENSIVE_PATHS = frozenset(
    {
        "/fragments/history-build",
        "/fragments/history-import",
        "/fragments/country-import",
        "/api/league-history/build",
        "/api/league-history/import",
        "/api/country-history/import",
        "/api/refresh",
    }
)

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Content-Security-Policy": (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://unpkg.com; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src https://fonts.gstatic.com; "
        "img-src 'self' data:; "
        "connect-src 'self'"
    ),
    "Strict-Transport-Security": "max-age=63072000; includeSubDomains; preload",
}


def configured_admin_token() -> str:
    return os.environ.get(ADMIN_TOKEN_ENV, "").strip()


ADMIN_SESSION_MAX_AGE_SECONDS = 12 * 3600


def _session_signature(token: str, expires_at: int) -> str:
    return hmac.new(
        token.encode("utf-8"),
        f"admin-session:{expires_at}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def make_admin_session_value(token: str, *, now: float | None = None) -> str:
    """Session cookie value: "<expiry>.<hmac>". The admin token itself never
    leaves the server, so a leaked cookie only grants access until it
    expires, and rotating ADMIN_TOKEN invalidates every outstanding session."""
    issued = time.time() if now is None else now
    expires_at = int(issued) + ADMIN_SESSION_MAX_AGE_SECONDS
    return f"{expires_at}.{_session_signature(token, expires_at)}"


def _session_value_is_valid(value: str, token: str, *, now: float | None = None) -> bool:
    expires_raw, sep, signature = value.partition(".")
    if not sep or not expires_raw.isdigit() or not signature:
        return False
    expires_at = int(expires_raw)
    current = time.time() if now is None else now
    if expires_at <= current:
        return False
    return hmac.compare_digest(signature, _session_signature(token, expires_at))


def is_admin_session_valid(request: Request) -> bool:
    """Checks only the /admin login cookie, for pages that need to branch
    between a login form and the real content rather than raise a 401."""
    configured = configured_admin_token()
    if not configured:
        return False
    supplied = request.cookies.get(ADMIN_SESSION_COOKIE, "")
    return bool(supplied) and _session_value_is_valid(supplied, configured)


async def require_admin(request: Request) -> None:
    """Guard for endpoints that scrape upstream or write to the database.

    Accepted credentials: an X-Admin-Token header, an admin_token form
    field (POST), or the signed /admin session cookie set after logging in
    there. The token is deliberately NOT accepted as a query parameter —
    URLs end up in access logs, browser history and Referer headers. When
    ADMIN_TOKEN is not configured the endpoints stay disabled so a fresh
    deployment is closed by default.
    """
    configured = configured_admin_token()
    if not configured:
        raise HTTPException(
            status_code=503,
            detail="Admin actions are disabled. Set the ADMIN_TOKEN environment variable to enable imports.",
        )

    if is_admin_session_valid(request):
        return

    supplied = request.headers.get("x-admin-token", "")
    if not supplied and request.method == "POST":
        content_type = request.headers.get("content-type", "")
        if "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type:
            form = await request.form()
            supplied = str(form.get("admin_token", ""))

    if not supplied or not hmac.compare_digest(supplied, configured):
        raise HTTPException(status_code=401, detail="Invalid or missing admin token.")


class RateLimiter:
    """Sliding-window per-key limiter. Single-process, in-memory.

    Runs inside the (single-threaded) event loop, so no locking is needed
    as long as allow() never awaits.
    """

    def __init__(self, limit: int, window_seconds: float) -> None:
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self.window
        hits = self._hits.get(key)
        if hits is None:
            hits = deque()
            self._hits[key] = hits
        while hits and hits[0] < cutoff:
            hits.popleft()
        if len(hits) >= self.limit:
            return False
        hits.append(now)
        if len(self._hits) > 10_000:
            self._prune(cutoff)
        return True

    def _prune(self, cutoff: float) -> None:
        stale = [key for key, hits in self._hits.items() if not hits or hits[-1] < cutoff]
        for key in stale:
            del self._hits[key]


CLIENT_IP_HEADER_ENV = "CLIENT_IP_HEADER"
TRUSTED_PROXY_HOPS_ENV = "TRUSTED_PROXY_HOPS"


def _trusted_proxy_hops() -> int:
    try:
        return max(1, int(os.environ.get(TRUSTED_PROXY_HOPS_ENV, "1")))
    except ValueError:
        return 1


def client_ip(request: Request) -> str:
    """Best-effort client IP for rate limiting.

    The leftmost X-Forwarded-For entry is whatever the client sent, so
    trusting it lets anyone dodge the rate limiter by sending a fresh fake
    IP per request. Instead:

    - if CLIENT_IP_HEADER is set (e.g. "cf-connecting-ip"), use that header,
      which the edge proxy overwrites rather than appends to;
    - otherwise take the entry TRUSTED_PROXY_HOPS (default 1) from the right
      of X-Forwarded-For, i.e. the address our own proxy saw connecting.
    """
    header_name = os.environ.get(CLIENT_IP_HEADER_ENV, "").strip().lower()
    if header_name:
        value = request.headers.get(header_name, "").strip()
        if value:
            return value

    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        entries = [part.strip() for part in forwarded.split(",") if part.strip()]
        if entries:
            hops = _trusted_proxy_hops()
            return entries[max(0, len(entries) - hops)]
    return request.client.host if request.client else "unknown"
