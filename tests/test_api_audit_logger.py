import json
from types import SimpleNamespace

from backend.app.services import api_audit_logger as audit_module


def test_sanitize_redacts_credentials_but_keeps_symbol_tokens():
    payload = {
        "api_key": "secret-key",
        "client_code": "AB123",
        "pin": "123456",
        "totp": "654321",
        "jwtToken": "jwt-value",
        "refreshToken": "refresh-value",
        "feedToken": "feed-value",
        "angel_totp_secret": "totp-seed",
        "api_secret": "api-secret",
        "exchange_tokens": {"NSE": ["3045"]},
        "symboltoken": "3045",
    }
    cleaned = audit_module.sanitize(payload)
    assert cleaned["api_key"] == "[REDACTED]"
    assert cleaned["client_code"] == "[REDACTED]"
    assert cleaned["pin"] == "[REDACTED]"
    assert cleaned["totp"] == "[REDACTED]"
    assert cleaned["jwtToken"] == "[REDACTED]"
    assert cleaned["refreshToken"] == "[REDACTED]"
    assert cleaned["feedToken"] == "[REDACTED]"
    assert cleaned["angel_totp_secret"] == "[REDACTED]"
    assert cleaned["api_secret"] == "[REDACTED]"
    assert cleaned["exchange_tokens"]["NSE"] == ["3045"]
    assert cleaned["symboltoken"] == "3045"


def test_sanitize_redacts_bearer_and_inline_secret_text():
    value = "Authorization: Bearer abc.def.ghi, api_key=topsecret"
    cleaned = audit_module.sanitize(value)
    assert "abc.def.ghi" not in cleaned
    assert "topsecret" not in cleaned
    assert "[REDACTED]" in cleaned


def test_request_and_response_are_written_to_separate_files(tmp_path, monkeypatch):
    from backend.app.db.session import init_db
    init_db()
    monkeypatch.setattr(
        audit_module,
        "get_settings",
        lambda: SimpleNamespace(api_log_dir=str(tmp_path)),
    )
    audit = audit_module.ApiAuditLogger()
    event_id = audit.request("getMarketData", {"symboltoken": "3045", "api_key": "private"})
    audit.response(
        event_id,
        "getMarketData",
        success=True,
        response={"status": True, "data": [{"symboltoken": "3045"}]},
        duration_ms=12.345,
    )

    request_file = tmp_path / "apiRequest.log"
    response_file = tmp_path / "apiResponse.log"
    assert request_file.exists()
    assert response_file.exists()

    request_record = json.loads(request_file.read_text(encoding="utf-8").splitlines()[0])
    response_record = json.loads(response_file.read_text(encoding="utf-8").splitlines()[0])
    assert request_record["event_id"] == response_record["event_id"] == event_id
    assert request_record["request"]["api_key"] == "[REDACTED]"
    assert request_record["request"]["symboltoken"] == "3045"
    assert response_record["success"] is True
    assert response_record["duration_ms"] == 12.35

    for logger in audit._loggers.values():
        for handler in logger.handlers:
            handler.close()
            logger.removeHandler(handler)



def test_error_records_are_written_and_read_newest_first(tmp_path, monkeypatch):
    from backend.app.db.session import init_db
    init_db()
    monkeypatch.setattr(
        audit_module,
        "get_settings",
        lambda: SimpleNamespace(api_log_dir=str(tmp_path)),
    )
    audit = audit_module.ApiAuditLogger()
    event_one = audit.request("GET /api/v1/test")
    audit.error(event_one, "GET /api/v1/test", status_code=500, error={"detail": "failure"})
    event_two = audit.request("GET /api/v1/other")
    audit.response(event_two, "GET /api/v1/other", success=True, status_code=200, response={"ok": True})
    assert audit.records("error", 10)[0]["event_id"] == event_one
    assert audit.records("response", 10)[0]["event_id"] == event_two
    for logger in audit._loggers.values():
        for handler in logger.handlers:
            handler.close()
            logger.removeHandler(handler)
