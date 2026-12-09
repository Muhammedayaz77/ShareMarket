"""Create ShareMarket initial schema for SQLite and MySQL.

Revision ID: 0001_initial_schema
Revises:
"""
from alembic import op
from backend.app.db.session import Base
from backend.app.models import entities  # noqa: F401

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    # SQLAlchemy metadata uses portable types and constraints for SQLite/MySQL.
    Base.metadata.create_all(bind=op.get_bind())

def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
