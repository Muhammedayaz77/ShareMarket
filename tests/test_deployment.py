from backend.app.core.config import Settings


def test_passenger_wsgi_exports_wsgi_callable():
    from passenger_wsgi import application

    assert callable(application)


def test_production_configuration_rejects_missing_access_key():
    try:
        Settings(
            app_env="production",
            database_url="mysql+pymysql://user:pass@localhost/sharemarket",
            sharemarket_access_key="",
        )
    except ValueError as exc:
        assert "SHAREMARKET_ACCESS_KEY" in str(exc)
    else:
        raise AssertionError("Production must reject a missing access key.")


def test_production_configuration_rejects_sqlite():
    try:
        Settings(
            app_env="production",
            database_url="sqlite:///./data/sharemarket.db",
            sharemarket_access_key="x" * 40,
        )
    except ValueError as exc:
        assert "MySQL" in str(exc)
    else:
        raise AssertionError("Production must reject SQLite.")


def test_production_configuration_keeps_live_orders_disabled():
    settings = Settings(
        app_env="production",
        database_url="mysql+pymysql://user:pass@localhost/sharemarket",
        sharemarket_access_key="x" * 40,
    )
    assert settings.live_orders_enabled is False
    assert settings.auto_trading_enabled is False
