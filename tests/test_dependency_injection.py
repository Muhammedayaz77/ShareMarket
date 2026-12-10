from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.core.dependencies import get_angel_one_service, get_database_handler
from backend.app.db.session import Base
from backend.app.models import entities  # noqa: F401
from backend.app.services.angel_one import angel_one_service
from backend.app.services.database_handler import DatabaseHandler


def test_angel_one_service_is_injected_as_application_singleton():
    assert get_angel_one_service() is angel_one_service


def test_database_handler_is_constructed_with_injected_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        handler = get_database_handler(db)
        assert isinstance(handler, DatabaseHandler)
        assert handler.db is db
    engine.dispose()
