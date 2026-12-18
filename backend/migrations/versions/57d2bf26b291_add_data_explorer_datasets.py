"""Store immutable Data Explorer table snapshots."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "57d2bf26b291"
down_revision = "a3af6f1ac793"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "data_explorer_datasets",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column(
            "chat_id",
            sa.UUID(),
            sa.ForeignKey("chats.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "message_id",
            sa.UUID(),
            sa.ForeignKey("messages.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("attachment_id", sa.UUID(), nullable=False),
        sa.Column("columns", JSONB(), nullable=False),
        sa.Column("rows", JSONB(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("data_explorer_datasets")
