"""Add dashboard query indexes."""

from typing import Sequence, Union

from alembic import op

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_review_logs_user_reviewed_at",
        "review_logs",
        ["user_id", "reviewed_at"],
        unique=False,
    )
    op.create_index(
        "ix_study_sessions_user_started_at",
        "study_sessions",
        ["user_id", "started_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_study_sessions_user_started_at", table_name="study_sessions")
    op.drop_index("ix_review_logs_user_reviewed_at", table_name="review_logs")
