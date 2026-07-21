"""Add correct answer counter and learned timestamp to card progress."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("card_progress") as batch_op:
        batch_op.add_column(
            sa.Column("correct_answers", sa.Integer(), nullable=False, server_default="0"),
        )
        batch_op.add_column(
            sa.Column("learned_at", sa.DateTime(timezone=True), nullable=True),
        )


def downgrade() -> None:
    with op.batch_alter_table("card_progress") as batch_op:
        batch_op.drop_column("learned_at")
        batch_op.drop_column("correct_answers")
