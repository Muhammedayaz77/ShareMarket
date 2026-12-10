import json
from pathlib import Path

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from backend.app.db.session import Base
from backend.app.models import entities  # noqa: F401
from backend.app.models.entities import Candle, Instrument
from backend.app.services.database_handler import DatabaseHandler, seed_historical_csv_data


def test_committed_historical_csvs_seed_database_once():
    repository_root = Path(__file__).resolve().parents[1]
    manifest = json.loads(
        (repository_root / "data" / "historical_test_data" / "manifest.json").read_text(encoding="utf-8")
    )
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as db:
        result = seed_historical_csv_data(db, repository_root)

        assert result["status"] == "LOADED"
        assert result["candles_imported"] == manifest["total_rows"]
        assert db.scalar(select(func.count(Instrument.id))) == len(manifest["symbols"])
        assert db.scalar(select(func.count(Candle.id))) == manifest["total_rows"]

        status = DatabaseHandler(db).get_data_status()
        assert status["total_candles"] == manifest["total_rows"]
        assert status["active_instruments"] == len(manifest["symbols"])
        assert {item["provider"] for item in status["datasets"]} == {"YAHOO_FINANCE"}

        second_run = seed_historical_csv_data(db, repository_root)
        assert second_run["status"] == "ALREADY_LOADED"
        assert db.scalar(select(func.count(Candle.id))) == manifest["total_rows"]

    engine.dispose()
