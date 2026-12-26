"""Run Alembic migrations for the production ShareMarket cPanel application.

This file is intended for cPanel Setup Python App -> Execute Python Script.
It uses the environment variables configured for the Python application and
refuses to run unless APP_ENV=production and DATABASE_URL is MySQL.
"""
from __future__ import annotations

import os
import sys
import traceback
from pathlib import Path


def main() -> int:
    repository_root = Path(__file__).resolve().parents[1]
    os.chdir(repository_root)
    sys.path.insert(0, str(repository_root))

    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, text

    from backend.app.core.config import get_settings

    settings = get_settings()
    if settings.app_env.lower() != "production":
        raise RuntimeError("Refusing migration: APP_ENV must be production.")
    if not settings.database_url.startswith("mysql+pymysql://"):
        raise RuntimeError("Refusing migration: DATABASE_URL must use mysql+pymysql.")

    config = Config(str(repository_root / "alembic.ini"))
    config.set_main_option("script_location", str(repository_root / "migrations"))
    config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))

    # Verify connectivity before changing the schema. Never print the URL/password.
    engine = create_engine(settings.database_url, pool_pre_ping=True, pool_recycle=280)
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        print("Production MySQL connectivity: OK")
    finally:
        engine.dispose()

    print("Starting Alembic upgrade to head...")
    command.upgrade(config, "head")
    print("Alembic migration completed successfully.")

    # Print the resulting revision without exposing connection details.
    command.current(config, verbose=False)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        print("Alembic migration FAILED. Details follow (check for secrets before sharing logs):")
        traceback.print_exc()
        raise SystemExit(1)
