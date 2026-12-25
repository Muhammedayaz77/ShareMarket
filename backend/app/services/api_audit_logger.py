"""Sanitized Angel One API audit logging."""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any
from uuid import uuid4

from backend.app.core.config import get_settings

_SENSITIVE_KEYS = re.compile(
    r"(api.?key|client.?code|pin|password|secret|token|authorization|jwt|refresh|feed.?token|otp)",
    re.IGNORECASE,
)
_SENSITIVE_TEXT = re.compile(
    r"(?i)(bearer\\s+)[A-Za-z0-9._~+/-]+=*|"
    r"((?:api.?key|client.?code|pin|password|secret|jwt.?token|refresh.?token|feed.?token|otp)\\s*[:=]\\s*)[^,\\s]+"
)


def sanitize(value: Any, key: str = "") -> Any:
    if _SENSITIVE_KEYS.search(key):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(k): sanitize(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [sanitize(item) for item in value]
    if isinstance(value, str):
        return _SENSITIVE_TEXT.sub(
            lambda match: (match.group(1) or match.group(2) or "") + "[REDACTED]",
            value,
        )
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return str(value)


class ApiAuditLogger:
    def __init__(self) -> None:
        self._loggers: dict[str, logging.Logger] = {}

    def _logger(self, kind: str) -> logging.Logger:
        if kind in self._loggers:
            return self._loggers[kind]
        settings = get_settings()
        configured = getattr(settings, "api_log_dir", "")
        root = Path(__file__).resolve().parents[3]
        log_dir = Path(configured).expanduser() if configured else root / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        logger = logging.getLogger(f"sharemarket.api_audit.{kind}")
        logger.setLevel(logging.INFO)
        logger.propagate = False
        if not logger.handlers:
            handler = RotatingFileHandler(
                log_dir / f"api{kind.title()}.log",
                maxBytes=2_000_000,
                backupCount=5,
                encoding="utf-8",
            )
            handler.setFormatter(logging.Formatter("%(message)s"))
            logger.addHandler(handler)
        self._loggers[kind] = logger
        return logger

    def write(self, kind: str, event: dict[str, Any]) -> None:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_id": event.get("event_id") or uuid4().hex,
            **sanitize(event),
        }
        self._logger(kind).info(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    def request(self, operation: str, payload: Any = None) -> str:
        event_id = uuid4().hex
        self.write("request", {
            "event_id": event_id,
            "operation": operation,
            "request": payload,
        })
        return event_id

    def response(
        self,
        event_id: str,
        operation: str,
        *,
        success: bool,
        response: Any = None,
        error: str | None = None,
        duration_ms: float | None = None,
    ) -> None:
        self.write("response", {
            "event_id": event_id,
            "operation": operation,
            "success": success,
            "response": response,
            "error": error,
            "duration_ms": duration_ms,
        })


api_audit_logger = ApiAuditLogger()
