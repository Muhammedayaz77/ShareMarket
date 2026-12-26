import os

os.environ["ANGEL_CREDENTIALS_ENCRYPTION_KEY"] = "YWJjZGVmMDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODk="

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.personal_session import issue_session

_session, _csrf = issue_session()
client = TestClient(app, headers={"X-CSRF-Token": _csrf})
client.cookies.set("sharemarket_session", _session)
client.cookies.set("sharemarket_csrf", _csrf)



def test_personal_session_uses_unique_tokens_and_expires():
    from backend.app.core.personal_session import issue_session, validate_session
    first, first_csrf = issue_session(now=1_800_000_000)
    second, second_csrf = issue_session(now=1_800_000_000)
    assert first != second
    assert first_csrf != second_csrf
    assert validate_session(first, now=1_800_000_000)
    assert not validate_session(first, now=1_800_000_000 + 8 * 60 * 60 + 1)


def test_csrf_token_must_match_cookie_and_header():
    from backend.app.core.personal_session import issue_session, validate_csrf
    _, csrf = issue_session()
    assert validate_csrf(csrf, csrf)
    assert not validate_csrf(csrf, "tampered")

def test_successful_mpin_connect_issues_secure_personal_session(monkeypatch):
    from fastapi.testclient import TestClient
    from backend.app.core.dependencies import get_angel_one_service
    from backend.app.core.personal_session import SESSION_COOKIE, validate_session
    class FakeAngel:
        def connect(self, pin):
            assert pin == "1234"
            return {"connected": True}
    app.dependency_overrides[get_angel_one_service] = lambda: FakeAngel()
    try:
        response = TestClient(app).post("/api/v1/broker/angelone/connect", json={"pin": "1234"})
        assert response.status_code == 200
        assert response.json()["connected"] is True
        cookie = response.cookies.get(SESSION_COOKIE)
        assert validate_session(cookie)
        assert "httponly" in response.headers.get("set-cookie", "").lower()
    finally:
        app.dependency_overrides.pop(get_angel_one_service, None)


def test_failed_mpin_connect_does_not_issue_session():
    from fastapi.testclient import TestClient
    from backend.app.core.dependencies import get_angel_one_service
    from backend.app.core.personal_session import SESSION_COOKIE
    class FakeAngel:
        def connect(self, pin):
            raise RuntimeError("Invalid MPIN")
    app.dependency_overrides[get_angel_one_service] = lambda: FakeAngel()
    try:
        response = TestClient(app).post("/api/v1/broker/angelone/connect", json={"pin": "1234"})
        assert response.status_code == 502
        assert response.cookies.get(SESSION_COOKIE) is None
    finally:
        app.dependency_overrides.pop(get_angel_one_service, None)

def test_private_api_rejects_missing_personal_session():
    unauthenticated = TestClient(app)
    response = unauthenticated.get("/api/v1/system/settings")
    assert response.status_code == 401


def test_personal_session_rejects_tampered_cookie():
    unauthenticated = TestClient(app)
    unauthenticated.cookies.set("sharemarket_session", "1.invalid")
    response = unauthenticated.get("/api/v1/system/settings")
    assert response.status_code == 401


def test_personal_session_requires_csrf_for_mutating_private_requests():
    no_csrf = TestClient(app)
    no_csrf.cookies.set("sharemarket_session", _session)
    no_csrf.cookies.set("sharemarket_csrf", _csrf)
    response = no_csrf.put("/api/v1/system/log-retention", json={"days": 5})
    assert response.status_code == 403


def test_health_endpoint_returns_ok() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_auto_trading_is_off_by_default() -> None:
    response = client.get("/api/v1/system/status")
    assert response.status_code == 200
    body = response.json()
    assert body["auto_trading_enabled"] is False
    assert body["live_orders_enabled"] is False


def test_homepage_is_served() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "HIND TECH GROUP" in response.text
    assert "no-store" in response.headers.get("cache-control", "")


def test_dashboard_javascript_is_never_cached():
    response = client.get("/static/js/app.js")
    assert response.status_code == 200
    assert "no-store" in response.headers.get("cache-control", "")
    assert "ShareMarket private access" not in response.text
    assert "Application access key" not in response.text


def test_static_css_is_mounted() -> None:
    response = client.get("/static/css/styles.css")
    assert response.status_code == 200
    assert "font-family" in response.text


def test_broker_is_not_connected_without_credentials() -> None:
    response = client.get("/api/v1/broker/angelone/status")
    assert response.status_code == 200
    assert response.json()["connected"] is False


def test_safe_system_settings_are_exposed_without_secrets() -> None:
    response = client.get("/api/v1/system/settings")
    assert response.status_code == 200
    body = response.json()
    assert body["initial_capital_inr"] == 5000
    assert body["max_capital_inr"] == 10000
    assert body["min_risk_per_trade_inr"] == 25
    assert body["max_risk_per_trade_inr"] == 50
    assert body["daily_loss_limit_inr"] == 100
    assert body["max_simultaneous_positions"] == 1
    assert body["auto_trading_enabled"] is False
    assert body["live_orders_enabled"] is False
    assert "angel_api_key" not in body
    assert "angel_totp_secret" not in body


def test_settings_navigation_target_exists() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert 'id="settings"' in response.text
    assert 'id="logs"' in response.text
    assert 'id="profile"' in response.text
    assert 'id="option-chain"' in response.text
    assert 'href="#profile"' in response.text
    assert 'href="#option-chain"' in response.text
    assert 'data-log-category="request"' in response.text
    assert 'data-log-category="response"' in response.text
    assert 'data-log-category="error"' in response.text
    assert 'id="mobile-menu-toggle"' in response.text


def test_database_models_initialize_and_include_trading_tables():
    from backend.app.db.session import Base, init_db
    from backend.app.models import entities  # noqa: F401
    init_db()
    expected = {"instruments", "market_candles", "scan_runs", "signals", "orders", "positions", "trade_journal", "app_configuration", "app_runtime_settings", "api_audit_logs", "option_quote_snapshots"}
    assert expected.issubset(set(Base.metadata.tables))


def test_manual_live_orders_are_locked_by_default():
    response = client.post("/api/v1/trading/live/orders", json={
        "symbol": "SBIN", "symbol_token": "3045", "side": "BUY", "quantity": 1,
        "limit_price": "100", "stop_loss": "99", "target": "102",
        "requested_risk": "25", "quote_timestamp": "2026-12-09T09:30:00+05:30",
        "idempotency_key": "test-order-key-001",
    })
    assert response.status_code == 403
    status = client.get("/api/v1/system/status").json()
    assert status["live_orders_enabled"] is False


def test_angel_settings_endpoint_never_returns_credentials():
    response = client.get("/api/v1/broker/angelone/settings")
    assert response.status_code == 200
    body = response.json()
    assert "api_key" not in body
    assert "client_code" not in body
    assert "totp_secret" not in body
    assert set(body["configured_fields"]) == {"api_key", "client_code", "totp_secret"}


def test_angel_settings_update_fails_closed_without_encryption_key(monkeypatch):
    from backend.app.core.config import get_settings
    monkeypatch.delenv("ANGEL_CREDENTIALS_ENCRYPTION_KEY", raising=False)
    get_settings.cache_clear()
    try:
        response = client.put("/api/v1/broker/angelone/settings", json={
            "api_key": "example-api-key-123",
            "client_code": "EXAMPLE123",
            "totp_secret": "JBSWY3DPEHPK3PXP",
        })
        assert response.status_code == 503
        assert "ANGEL_CREDENTIALS_ENCRYPTION_KEY" in response.json()["detail"]
    finally:
        get_settings.cache_clear()


def test_angel_settings_update_persists_only_ciphertext(monkeypatch):
    import base64
    from backend.app.core.config import get_settings
    from backend.app.db.session import SessionLocal
    from backend.app.models.entities import AppConfiguration
    key = base64.urlsafe_b64encode(b"abcdef0123456789abcdef0123456789").decode("ascii")
    monkeypatch.setenv("ANGEL_CREDENTIALS_ENCRYPTION_KEY", key)
    get_settings.cache_clear()
    _new_session, _new_csrf = issue_session()
    client.cookies.set("sharemarket_session", _new_session)
    client.cookies.set("sharemarket_csrf", _new_csrf)
    client.headers.update({"X-CSRF-Token": _new_csrf})
    api_key = "test-angel-api-secret-123"
    client_code = "TESTCLIENT123"
    totp_secret = "JBSWY3DPEHPK3PXP"
    try:
        response = client.put("/api/v1/broker/angelone/settings", json={
            "api_key": api_key, "client_code": client_code, "totp_secret": totp_secret,
        })
        assert response.status_code == 200
        status = client.get("/api/v1/broker/angelone/settings").json()
        assert status["configured"] is True
        assert status["credential_source"] == "encrypted_database"
        with SessionLocal() as db:
            row = db.get(AppConfiguration, 1)
            assert row is not None
            assert api_key not in row.encrypted_payload
            assert client_code not in row.encrypted_payload
            assert totp_secret not in row.encrypted_payload
    finally:
        with SessionLocal.begin() as db:
            row = db.get(AppConfiguration, 1)
            if row is not None:
                db.delete(row)
        monkeypatch.setenv("ANGEL_CREDENTIALS_ENCRYPTION_KEY", "YWJjZGVmMDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODk=")
        get_settings.cache_clear()
        _restored_session, _restored_csrf = issue_session()
        client.cookies.set("sharemarket_session", _restored_session)
        client.cookies.set("sharemarket_csrf", _restored_csrf)
        client.headers.update({"X-CSRF-Token": _restored_csrf})


def test_github_preview_cannot_read_private_api_without_personal_session():
    response = TestClient(app).get("/api/v1/system/settings", headers={
        "X-ShareMarket-Client-Environment": "github-preview",
    })
    assert response.status_code == 401


def test_github_preview_blocks_mutating_requests_before_route_execution():
    response = client.post("/api/v1/trading/paper/orders", json={}, headers={
        "X-ShareMarket-Client-Environment": "github-preview",
    })
    assert response.status_code == 403
    assert "read-only" in response.json()["detail"].lower()


def test_github_pages_cors_preflight_allows_required_headers():
    response = client.options(
        "/api/v1/system/settings",
        headers={
            "Origin": "https://muhammedayaz77.github.io",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "x-csrf-token,x-sharemarket-client-environment",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://muhammedayaz77.github.io"


def test_server_public_ip_refresh_is_persisted(monkeypatch):
    from types import SimpleNamespace
    from backend.app.api.routes import broker as broker_routes
    from backend.app.db.session import SessionLocal, init_db
    from backend.app.models.entities import AppRuntimeSetting

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"ip": "203.0.113.45"}

    monkeypatch.setattr(broker_routes.httpx, "get", lambda *args, **kwargs: FakeResponse())
    init_db()
    try:
        response = client.post("/api/v1/broker/angelone/network-info/refresh")
        assert response.status_code == 200
        assert response.json()["public_ip"] == "203.0.113.45"
        saved = client.get("/api/v1/broker/angelone/network-info")
        assert saved.status_code == 200
        assert saved.json()["public_ip"] == "203.0.113.45"
        with SessionLocal() as db:
            row = db.get(AppRuntimeSetting, "angelone_public_ip")
            assert row is not None
            assert row.value == "203.0.113.45"
    finally:
        with SessionLocal.begin() as db:
            row = db.get(AppRuntimeSetting, "angelone_public_ip")
            if row is not None:
                db.delete(row)


def test_system_logs_endpoint_returns_supported_categories():
    for category in ("request", "response", "error"):
        response = client.get(f"/api/v1/system/logs?category={category}")
        assert response.status_code == 200
        assert response.json()["category"] == category
        assert isinstance(response.json()["items"], list)


def test_log_retention_setting_accepts_one_to_thirty_days_and_persists():
    response = client.get("/api/v1/system/log-retention")
    assert response.status_code == 200
    assert response.json()["days"] == 3
    updated = client.put("/api/v1/system/log-retention", json={"days": 7})
    assert updated.status_code == 200
    assert updated.json()["days"] == 7
    assert client.get("/api/v1/system/log-retention").json()["days"] == 7
    invalid = client.put("/api/v1/system/log-retention", json={"days": 31})
    assert invalid.status_code == 422
    client.put("/api/v1/system/log-retention", json={"days": 3})


def test_api_audit_logs_are_persisted_and_expired_rows_are_deleted():
    from datetime import datetime, timedelta, timezone
    from backend.app.db.session import SessionLocal, init_db
    from backend.app.models.entities import ApiAuditLog
    from backend.app.services.api_audit_logger import api_audit_logger

    init_db()
    api_audit_logger.set_retention_days(3)
    old_time = datetime.now(timezone.utc) - timedelta(days=4)
    with SessionLocal.begin() as db:
        db.add(ApiAuditLog(
            event_id="expired-test-event", category="error",
            operation="GET /api/v1/expired-test", timestamp=old_time,
            payload={"error": "test expired record"},
        ))
    response = client.get("/api/v1/system/logs?category=error&limit=200")
    assert response.status_code == 200
    assert all(item["event_id"] != "expired-test-event" for item in response.json()["items"])
    with SessionLocal() as db:
        assert db.query(ApiAuditLog).filter_by(event_id="expired-test-event").first() is None
