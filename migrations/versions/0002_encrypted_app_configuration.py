"""Add encrypted single-user application configuration.

Revision ID: 0002_encrypted_app_configuration
Revises: 0001_initial_schema
"""
from alembic import op
from sqlalchemy import Column, DateTime, Integer, Text, inspect

revision = "0002_encrypted_app_configuration"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The app's startup create_all may have created this table before Alembic runs.
    if "app_configuration" not in inspect(op.get_bind()).get_table_names():
        op.create_table(
            "app_configuration",
            Column("id", Integer(), primary_key=True),
            Column("encrypted_payload", Text(), nullable=False),
            Column("updated_at", DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    if "app_configuration" in inspect(op.get_bind()).get_table_names():
        op.drop_table("app_configuration")
