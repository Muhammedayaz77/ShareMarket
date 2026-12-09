from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.db.session import Base
from backend.app.models.entities import Order, Position
from backend.app.services.paper_trading import monitor_paper_position, open_paper_position


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


def _open(db, side="BUY"):
    return open_paper_position(
        db,
        symbol="TEST",
        token="12345",
        side=side,
        quantity=1,
        price=Decimal("100"),
        idempotency_key=f"paper-protection-{side}",
        stop_loss=Decimal("98") if side == "BUY" else Decimal("102"),
        target=Decimal("104") if side == "BUY" else Decimal("96"),
    )


def test_paper_order_persists_stop_and_target_for_monitoring(db):
    _open(db)
    order = db.scalar(select(Order))
    assert order.request_payload["stop_loss"] == "98"
    assert order.request_payload["target"] == "104"


def test_paper_long_position_closes_at_stop_loss(db):
    _open(db)
    result = monitor_paper_position(
        db, "12345", Decimal("97"),
        datetime(2026, 12, 9, 5, 0, tzinfo=timezone.utc),
    )
    assert result is not None
    assert result["exit_reason"] == "STOP_LOSS"
    position = db.scalar(select(Position))
    assert position.status == "CLOSED"


def test_paper_short_position_closes_at_target(db):
    _open(db, side="SELL")
    result = monitor_paper_position(
        db, "12345", Decimal("95"),
        datetime(2026, 12, 9, 5, 0, tzinfo=timezone.utc),
    )
    assert result is not None
    assert result["exit_reason"] == "TARGET"
