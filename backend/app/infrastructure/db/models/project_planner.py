from datetime import date
from uuid import UUID

from app.infrastructure.db.config import Base
from sqlalchemy import CheckConstraint, ForeignKey, Text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship


class PlannerTaskORM(Base):
    __tablename__ = "planner_tasks"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    plan_id: Mapped[UUID] = mapped_column(
        ForeignKey("planner_plans.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int]
    content: Mapped[str] = mapped_column(Text)
    start_date: Mapped[date]
    end_date: Mapped[date]
    predecessor_ids: Mapped[list[UUID]] = mapped_column(ARRAY(PG_UUID(as_uuid=True)))
    __table_args__ = (
        CheckConstraint("end_date >= start_date", name="planner_task_dates"),
    )


class PlannerPlanORM(Base):
    __tablename__ = "planner_plans"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    chat_id: Mapped[UUID] = mapped_column(ForeignKey("chats.id", ondelete="CASCADE"))
    message_id: Mapped[UUID] = mapped_column(
        ForeignKey("messages.id", ondelete="CASCADE"), unique=True
    )
    start_date: Mapped[date | None]
    end_date: Mapped[date | None]
    tasks: Mapped[list[PlannerTaskORM]] = relationship(
        order_by=PlannerTaskORM.position, cascade="all, delete-orphan", lazy="raise"
    )
    __table_args__ = (
        CheckConstraint(
            "(start_date IS NULL) = (end_date IS NULL) AND end_date >= start_date",
            name="planner_project_dates",
        ),
    )
