"""Persist the last server public IP shown in the Angel One login dialog."""

from alembic import op
import sqlalchemy as sa

revision = "0003_server_ip_setting"
down_revision = "0002_encrypted_app_configuration"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if not sa.inspect(bind).has_table("app_runtime_settings"):
        op.create_table(
            "app_runtime_settings",
            sa.Column("key", sa.String(length=64), primary_key=True, nullable=False),
            sa.Column("value", sa.String(length=255), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    if sa.inspect(bind).has_table("app_runtime_settings"):
        op.drop_table("app_runtime_settings")
