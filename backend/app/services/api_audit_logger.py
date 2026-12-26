"""Safe, rotating audit logs for application-level Angel One API calls."""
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

_SENSITIVE_KEYS = {
    "apikey", "clientcode", "pin", "password", "secret", "totp", "totpsecret",
    "otp", "authorization", "jwt", "jwttoken", "refreshtoken", "feedtoken",
    "accesstoken", "sessiontoken", "token", "name", "email", "mobile",
    "mobileno", "phone", "phonenumber", "accountnumber",
}
_SENSITIVE_TEXT = re.compile(
    r"(?i)(bearer\s+)[A-Za-z0-9._~+/-]+=*|"
    r"((?:api[_ -]?key|client[_ -]?code|pin|password|secret|totp|otp|"
    r"jwt[_ -]?token|refresh[_ -]?token|feed[_ -]?token|access[_ -]?token)"
    r"\s*[:=]\s*)[^,;\s]+"
)


def _normalized_key(key: str) -> str:
    return re.sub(r"[^a-z0-9]", "", key.lower())


def sanitize(value: Any, key: str = "") -> Any:
    """Redact credential-like fields while preserving market symbol tokens."""
    normalized_key = _normalized_key(key)
    if normalized_key in _SENSITIVE_KEYS or normalized_key.endswith("secret"):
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
    """Writes correlated JSONL request and response records to separate files."""

    def __init__(self) -> None:
        self._loggers: dict[str, logging.Logger] = {}

    def _logger(self, kind: str) -> logging.Logger:
        if kind not in {"request", "response", "error"}:
            raise ValueError("kind must be 'request', 'response' or 'error'.")
        if kind in self._loggers:
            return self._loggers[kind]

        configured = get_settings().api_log_dir
        repo_root = Path(__file__).resolve().parents[3]
        log_dir = Path(configured).expanduser() if configured else repo_root / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)

        logger = logging.getLogger(f"sharemarket.api_audit.{kind}")
        logger.setLevel(logging.INFO)
        logger.propagate = False
        if not logger.handlers:
            filename = {"request": "apiRequest.log", "response": "apiResponse.log", "error": "apiError.log"}[kind]
            handler = RotatingFileHandler(
                log_dir / filename,
                maxBytes=2_000_000,
                backupCount=5,
                encoding="utf-8",
            )
            handler.setFormatter(logging.Formatter("%(message)s"))
            logger.addHandler(handler)
        self._loggers[kind] = logger
        return logger

    def _write(self, kind: str, event: dict[str, Any]) -> None:
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **sanitize(event),
        }
        try:
            self._logger(kind).info(
                json.dumps(record, ensure_ascii=False, separators=(",", ":"), default=str)
            )
        except OSError:
            # Diagnostics must never take down a market-data or broker request.
            logging.getLogger("sharemarket.api_audit").exception("Could not write API audit log")

    def request(self, operation: str, payload: Any = None) -> str:
        event_id = uuid4().hex
        self._write("request", {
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
        status_code: int | None = None,
    ) -> None:
        self._write("response", {
            "event_id": event_id, "operation": operation, "success": success,
            "status_code": status_code, "response": response, "error": error,
            "duration_ms": round(duration_ms, 2) if duration_ms is not None else None,
        })

    def error(self, event_id: str, operation: str, *, error: Any, status_code: int | None = None, duration_ms: float | None = None) -> None:
        self._write("error", {
            "event_id": event_id, "operation": operation, "status_code": status_code,
            "error": error, "duration_ms": round(duration_ms, 2) if duration_ms is not None else None,
        })

    def records(self, kind: str, limit: int = 100) -> list[dict[str, Any]]:
        if kind not in {"request", "response", "error"}:
            raise ValueError("Unsupported log category.")
        configured = get_settings().api_log_dir
        repo_root = Path(__file__).resolve().parents[3]
        log_dir = Path(configured).expanduser() if configured else repo_root / "logs"
        filename = {"request": "apiRequest.log", "response": "apiResponse.log", "error": "apiError.log"}[kind]
        path = log_dir / filename
        if not path.exists():
            return []
        result: list[dict[str, Any]] = []
        try:
            with path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    try:
                        item = json.loads(line)
                    except (json.JSONDecodeError, TypeError):
                        continue
                    if isinstance(item, dict):
                        result.append(item)
        except OSError:
            return []
        return list(reversed(result[-max(1, min(int(limit), 200)):]))


api_audit_logger = ApiAuditLogger()
