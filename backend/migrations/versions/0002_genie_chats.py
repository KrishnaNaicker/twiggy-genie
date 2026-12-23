"""genie chats and daily model spend"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "conversations",
        sa.Column(
            "pending", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False
        ),
    )
    op.add_column(
        "conversations",
        sa.Column("prompt_version", sa.Text(), server_default=sa.text("''"), nullable=False),
    )
    op.add_column("conversations", sa.Column("turn_id", sa.Uuid(), nullable=True))
    op.add_column(
        "conversations", sa.Column("busy_until", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_table(
        "model_spend",
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("scope", sa.Text(), nullable=False),
        sa.Column("micro_usd", sa.BigInteger(), nullable=False),
        sa.PrimaryKeyConstraint("day", "scope", name="pk_model_spend"),
    )
    # As in 0001: this closes Supabase's Data API, which would otherwise serve the table.
    op.execute("ALTER TABLE model_spend ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_table("model_spend")
    for column in ("busy_until", "turn_id", "prompt_version", "pending"):
        op.drop_column("conversations", column)
