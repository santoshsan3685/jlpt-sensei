"""retired questions

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa

from alembic import op

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "questions",
        sa.Column("retired", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.execute("ALTER POLICY questions_public_read ON questions USING (NOT is_mock AND NOT retired)")


def downgrade() -> None:
    op.execute("ALTER POLICY questions_public_read ON questions USING (NOT is_mock)")
    op.drop_column("questions", "retired")
