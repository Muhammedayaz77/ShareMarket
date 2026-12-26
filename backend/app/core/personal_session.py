"""Short-lived signed browser sessions for the personal ShareMarket dashboard."""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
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


def _valid_signed_value(value: str | None, purpose: str, now: int | None = None) -> bool:
    if not value:
        return False
    try:
        issued_text, nonce, supplied = value.split(".", 2)
        issued_at = int(issued_text)
    except (ValueError, TypeError):
        return False
    current = int(time.time() if now is None else now)
    if issued_at > current + 60 or current - issued_at > SESSION_TTL_SECONDS:
        return False
    payload = f"{issued_text}.{nonce}"
    return hmac.compare_digest(supplied, _signature(payload, purpose))


def issue_session(now: int | None = None) -> tuple[str, str]:
    issued_at = str(int(time.time() if now is None else now))
    session_nonce = secrets.token_urlsafe(32)
    csrf_nonce = secrets.token_urlsafe(32)
    session_payload = f"{issued_at}.{session_nonce}"
    csrf_payload = f"{issued_at}.{csrf_nonce}"
    return (
        f"{session_payload}.{_signature(session_payload, 'session')}",
        f"{csrf_payload}.{_signature(csrf_payload, 'csrf')}",
    )


def validate_session(value: str | None, now: int | None = None) -> bool:
    return _valid_signed_value(value, "session", now)


def validate_csrf(cookie_value: str | None, header_value: str | None) -> bool:
    if not cookie_value or not header_value or not hmac.compare_digest(cookie_value, header_value):
        return False
    return _valid_signed_value(cookie_value, "csrf")
