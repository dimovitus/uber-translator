"""Store multiple AI provider profiles per user."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "008"
down_revision: Union[str, None] = "007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("user_settings") as batch_op:
        batch_op.add_column(
            sa.Column("ai_profiles", sa.Text(), nullable=False, server_default="{}"),
        )

    connection = op.get_bind()
    rows = connection.execute(
        sa.text(
            "SELECT user_id, ai_provider, ai_api_key, ai_base_url, ai_model "
            "FROM user_settings WHERE ai_provider IS NOT NULL",
        ),
    ).fetchall()

    import json

    for row in rows:
        user_id, provider_id, api_key, base_url, model = row
        if not provider_id:
            continue
        payload = json.dumps(
            {
                provider_id: {
                    "api_key": api_key,
                    "base_url": base_url,
                    "model": model,
                },
            },
            ensure_ascii=False,
        )
        connection.execute(
            sa.text("UPDATE user_settings SET ai_profiles = :profiles WHERE user_id = :user_id"),
            {"profiles": payload, "user_id": user_id},
        )


def downgrade() -> None:
    with op.batch_alter_table("user_settings") as batch_op:
        batch_op.drop_column("ai_profiles")
