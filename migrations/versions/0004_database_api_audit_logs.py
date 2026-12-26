"""Persist API request, response and error audit events."""

from alembic import op
import sqlalchemy as sa

revision = "0004_database_api_audit_logs"
down_revision = "0003_server_ip_setting"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if not sa.inspect(bind).has_table("api_audit_logs"):
        op.create_table(
            "api_audit_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("event_id", sa.String(length=64), nullable=False),
            sa.Column("category", sa.String(length=16), nullable=False),
            sa.Column("operation", sa.String(length=255), nullable=False),
            sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
            sa.Column("payload", sa.JSON(), nullable=False),
        )
        op.create_index("ix_api_audit_logs_event_id", "api_audit_logs", ["event_id"])
        op.create_index("ix_api_audit_logs_category", "api_audit_logs", ["category"])
        op.create_index("ix_api_audit_logs_timestamp", "api_audit_logs", ["timestamp"])
        op.create_index("ix_api_audit_category_time", "api_audit_logs", ["category", "timestamp"])


def downgrade() -> None:
    bind = op.get_bind()
    if sa.inspect(bind).has_table("api_audit_logs"):
        op.drop_index("ix_api_audit_category_time", table_name="api_audit_logs")
        op.drop_index("ix_api_audit_logs_timestamp", table_name="api_audit_logs")
        op.drop_index("ix_api_audit_logs_category", table_name="api_audit_logs")
        op.drop_index("ix_api_audit_logs_event_id", table_name="api_audit_logs")
        op.drop_table("api_audit_logs")
