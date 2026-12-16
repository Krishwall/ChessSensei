"""add coach_feedback to move_analyses

Revision ID: b1c4e9f2a8d1
Revises: 9c0bfdc693d3
Create Date: 2026-12-16 19:20:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b1c4e9f2a8d1"
down_revision: str | Sequence[str] | None = "9c0bfdc693d3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "move_analyses",
        sa.Column("coach_feedback", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("move_analyses", "coach_feedback")
