"""Add uniqueness constraints and card term normalization."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("cards") as batch_op:
        batch_op.add_column(sa.Column("term_normalized", sa.Text(), nullable=True))

    op.execute("UPDATE cards SET term_normalized = lower(trim(term))")

    with op.batch_alter_table("cards") as batch_op:
        batch_op.alter_column("term_normalized", nullable=False)
        batch_op.create_unique_constraint(
            "uq_cards_deck_term_normalized",
            ["deck_id", "term_normalized"],
        )

    with op.batch_alter_table("decks") as batch_op:
        batch_op.create_unique_constraint(
            "uq_decks_user_name",
            ["user_id", "name"],
        )


def downgrade() -> None:
    with op.batch_alter_table("decks") as batch_op:
        batch_op.drop_constraint("uq_decks_user_name", type_="unique")

    with op.batch_alter_table("cards") as batch_op:
        batch_op.drop_constraint("uq_cards_deck_term_normalized", type_="unique")
        batch_op.drop_column("term_normalized")
