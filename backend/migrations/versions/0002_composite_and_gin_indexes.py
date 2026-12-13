"""Add composite B-tree and pg_trgm GIN indexes on complaints."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.create_index(
        "ix_complaints_snap_state_date",
        "complaints",
        ["snapshot_id", "state", "date_received"],
        unique=False,
    )
    op.create_index(
        "ix_complaints_snap_company_date",
        "complaints",
        ["snapshot_id", "company", "date_received"],
        unique=False,
    )
    op.create_index(
        "ix_complaints_snap_issue_date",
        "complaints",
        ["snapshot_id", "issue", "date_received"],
        unique=False,
    )
    op.create_index(
        "ix_complaints_snap_date_id",
        "complaints",
        ["snapshot_id", "date_received", "complaint_id"],
        unique=False,
    )
    op.execute(
        "CREATE INDEX ix_complaints_company_trgm ON complaints USING gin (company gin_trgm_ops)"
    )
    op.execute(
        "CREATE INDEX ix_complaints_issue_trgm ON complaints USING gin (issue gin_trgm_ops)"
    )


def downgrade():
    op.execute("DROP INDEX IF EXISTS ix_complaints_issue_trgm")
    op.execute("DROP INDEX IF EXISTS ix_complaints_company_trgm")
    op.drop_index("ix_complaints_snap_date_id", table_name="complaints")
    op.drop_index("ix_complaints_snap_issue_date", table_name="complaints")
    op.drop_index("ix_complaints_snap_company_date", table_name="complaints")
    op.drop_index("ix_complaints_snap_state_date", table_name="complaints")
