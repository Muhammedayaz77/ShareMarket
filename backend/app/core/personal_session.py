"""Short-lived signed browser sessions for the personal ShareMarket dashboard."""
from __future__ import annotations

import base64
import hashlib
import hmac
import time

from backend.app.core.config import get_settings

SESSION_COOKIE = "sharemarket_session"
CSRF_COOKIE = "sharemarket_csrf"
SESSION_TTL_SECONDS = 8 * 60 * 60


def _signing_key() -> bytes:
    configured = get_settings().angel_credentials_encryption_key.strip()
    if not configured:
        raise RuntimeError("ANGEL_CREDENTIALS_ENCRYPTION_KEY is required for secure dashboard sessions.")
    try:
        raw = base64.urlsafe_b64decode(configured + "=" * (-len(configured) % 4))
    except Exception:
        raw = configured.encode("utf-8")
    if len(raw) < 32:
        raise RuntimeError("ANGEL_CREDENTIALS_ENCRYPTION_KEY must decode to at least 32 bytes.")
    return hmac.new(raw, b"sharemarket-browser-session-v1", hashlib.sha256).digest()


def _signature(value: str, purpose: str) -> str:
    return hmac.new(_signing_key(), f"{purpose}:{value}".encode(), hashlib.sha256).hexdigest()


def issue_session(now: int | None = None) -> tuple[str, str]:
    issued_at = int(time.time() if now is None else now)
    session = f"{issued_at}.{_signature(str(issued_at), 'session')}"
    csrf_nonce = f"{issued_at}.{_signature(str(issued_at), 'csrf')}"
    return session, csrf_nonce


def validate_session(value: str | None, now: int | None = None) -> bool:
    if not value:
        return False
    try:
        issued_text, supplied = value.split(".", 1)
        issued_at = int(issued_text)
    except (ValueError, TypeError):
        return False
    current = int(time.time() if now is None else now)
    if issued_at > current + 60 or current - issued_at > SESSION_TTL_SECONDS:
        return False
    return hmac.compare_digest(supplied, _signature(issued_text, "session"))


def validate_csrf(cookie_value: str | None, header_value: str | None) -> bool:
    if not cookie_value or not header_value or not hmac.compare_digest(cookie_value, header_value):
        return False
    try:
        issued_text, supplied = cookie_value.split(".", 1)
        issued_at = int(issued_text)
    except (ValueError, TypeError):
        return False
    current = int(time.time())
    if issued_at > current + 60 or current - issued_at > SESSION_TTL_SECONDS:
        return False
    return hmac.compare_digest(supplied, _signature(issued_text, "csrf"))
