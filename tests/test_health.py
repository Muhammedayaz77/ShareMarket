from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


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


def test_static_css_is_mounted() -> None:
    response = client.get("/static/css/styles.css")
    assert response.status_code == 200
    assert "font-family" in response.text


def test_broker_is_not_connected_without_credentials() -> None:
    response = client.get("/api/v1/broker/angelone/status")
    assert response.status_code == 200
    assert response.json()["connected"] is False
