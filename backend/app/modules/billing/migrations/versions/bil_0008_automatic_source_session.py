"""Retain one automatic-draft source per clinic/session."""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "bil_0008"
down_revision = "bil_0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "invoices",
        sa.Column("automatic_source_session_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_index(
        "uq_invoices_automatic_source_session",
        "invoices",
        ["clinic_id", "automatic_source_session_id"],
        unique=True,
        postgresql_where=sa.text("automatic_source_session_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_invoices_automatic_source_session", table_name="invoices")
    op.drop_column("invoices", "automatic_source_session_id")
