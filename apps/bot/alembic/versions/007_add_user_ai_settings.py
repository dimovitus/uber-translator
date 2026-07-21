"""Add per-user AI provider settings."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "007"
down_revision: Union[str, None] = "006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("user_settings") as batch_op:
        batch_op.add_column(sa.Column("ai_provider", sa.String(32), nullable=True))
        batch_op.add_column(sa.Column("ai_api_key", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("ai_base_url", sa.String(512), nullable=True))
        batch_op.add_column(sa.Column("ai_model", sa.String(128), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("user_settings") as batch_op:
        batch_op.drop_column("ai_model")
        batch_op.drop_column("ai_base_url")
        batch_op.drop_column("ai_api_key")
        batch_op.drop_column("ai_provider")
