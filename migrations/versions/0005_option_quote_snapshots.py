"""Store option-chain snapshots for refresh-to-refresh OI changes."""

from alembic import op
import sqlalchemy as sa

revision = "0005_option_quote_snapshots"
down_revision = "0004_database_api_audit_logs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if not sa.inspect(bind).has_table("option_quote_snapshots"):
        op.create_table(
            "option_quote_snapshots",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("symbol_token", sa.String(length=32), nullable=False),
            sa.Column("expiry", sa.String(length=24), nullable=False),
            sa.Column("strike", sa.Numeric(16, 4), nullable=False),
            sa.Column("option_type", sa.String(length=2), nullable=False),
            sa.Column("open_interest", sa.Integer(), nullable=True),
            sa.Column("ltp", sa.Numeric(16, 4), nullable=True),
            sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_option_quote_snapshots_symbol_token", "option_quote_snapshots", ["symbol_token"])
        op.create_index("ix_option_quote_snapshots_captured_at", "option_quote_snapshots", ["captured_at"])
        op.create_index("ix_option_snapshot_token_time", "option_quote_snapshots", ["symbol_token", "captured_at"])


def downgrade() -> None:
    bind = op.get_bind()
    if sa.inspect(bind).has_table("option_quote_snapshots"):
        op.drop_index("ix_option_snapshot_token_time", table_name="option_quote_snapshots")
        op.drop_index("ix_option_quote_snapshots_captured_at", table_name="option_quote_snapshots")
        op.drop_index("ix_option_quote_snapshots_symbol_token", table_name="option_quote_snapshots")
        op.drop_table("option_quote_snapshots")
