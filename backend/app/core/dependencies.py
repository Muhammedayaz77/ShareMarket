from __future__ import annotations

from fastapi import Depends
from sqlalchemy.orm import Session

from backend.app.core.config import Settings, get_settings
from backend.app.db.session import get_db
from backend.app.repositories.market_data import MarketDataRepository
from backend.app.services.angel_one import AngelOneService, angel_one_service
from backend.app.services.database_handler import DatabaseHandler
from backend.app.services.instrument_master import InstrumentMasterService


def get_settings_dependency() -> Settings:
    """Provide validated application settings through FastAPI dependency injection."""
    return get_settings()


def get_angel_one_service() -> AngelOneService:
    """Inject the application-scoped Angel One adapter (one authenticated session)."""
    return angel_one_service


def get_market_data_repository(db: Session = Depends(get_db)) -> MarketDataRepository:
    return MarketDataRepository(db)


def get_database_handler(db: Session = Depends(get_db)) -> DatabaseHandler:
    return DatabaseHandler(db)


def get_instrument_master_service(
    repository: MarketDataRepository = Depends(get_market_data_repository),
) -> InstrumentMasterService:
    return InstrumentMasterService(repository)
