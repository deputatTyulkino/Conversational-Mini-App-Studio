"""Store project plans and their ordered tasks."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ARRAY

revision = "741cf6039e82"
down_revision = "57d2bf26b291"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "planner_plans",
        sa.Column("id", sa.UUID, primary_key=True),
        sa.Column(
            "chat_id",
            sa.UUID,
            sa.ForeignKey("chats.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "message_id",
            sa.UUID,
            sa.ForeignKey("messages.id", ondelete="CASCADE"),
            unique=True,
            nullable=False,
        ),
        sa.Column("start_date", sa.Date),
        sa.Column("end_date", sa.Date),
        sa.CheckConstraint(
            "(start_date IS NULL) = (end_date IS NULL) AND end_date >= start_date",
            name="planner_project_dates",
        ),
    )
    op.create_table(
        "planner_tasks",
        sa.Column("id", sa.UUID, primary_key=True),
        sa.Column(
            "plan_id",
            sa.UUID,
            sa.ForeignKey("planner_plans.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("start_date", sa.Date, nullable=False),
        sa.Column("end_date", sa.Date, nullable=False),
        sa.Column("predecessor_ids", ARRAY(sa.UUID()), nullable=False),
        sa.CheckConstraint("end_date >= start_date", name="planner_task_dates"),
    )
    op.create_index("ix_planner_tasks_plan_id", "planner_tasks", ["plan_id"])


def downgrade() -> None:
    op.drop_table("planner_tasks")
    op.drop_table("planner_plans")
