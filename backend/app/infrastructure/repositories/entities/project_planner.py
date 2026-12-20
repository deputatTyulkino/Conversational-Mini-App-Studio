from uuid import UUID

from app.domain.entities.project_planner.plan import PlanDomain, PlanTaskDomain
from app.domain.interfaces.entities.project_planner import IProjectPlannerRepo
from app.domain.logging.i_logger import ILogger
from app.domain.value_objects.date_interval import DateInterval
from app.infrastructure.db.models.project_planner import PlannerPlanORM, PlannerTaskORM
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload


class ProjectPlannerRepo(IProjectPlannerRepo):
    def __init__(self, session: AsyncSession, logger: ILogger):
        self.session = session
        self.logger = logger

    @staticmethod
    def _to_orm_model(plan: PlanDomain) -> PlannerPlanORM:
        return PlannerPlanORM(
            id=plan.id,
            chat_id=plan.chat_id,
            message_id=plan.message_id,
            start_date=plan.interval.start if plan.interval else None,
            end_date=plan.interval.end if plan.interval else None,
            tasks=[
                PlannerTaskORM(
                    id=task.id,
                    position=i,
                    content=task.content,
                    start_date=task.interval.start,
                    end_date=task.interval.end,
                    predecessor_ids=list(task.predecessor_ids),
                )
                for i, task in enumerate(plan.tasks)
            ],
        )

    @staticmethod
    def _to_domain_model(record: PlannerPlanORM) -> PlanDomain:
        interval = (
            DateInterval(record.start_date, record.end_date)
            if record.start_date is not None and record.end_date is not None
            else None
        )
        tasks = tuple(
            PlanTaskDomain(
                task.id,
                task.content,
                DateInterval(task.start_date, task.end_date),
                tuple(task.predecessor_ids),
            )
            for task in record.tasks
        )
        return PlanDomain(record.id, record.chat_id, record.message_id, interval, tasks)

    async def get_plan(
        self, plan_id: UUID, *, for_update: bool = False
    ) -> PlanDomain | None:
        if for_update:
            # Acquire the aggregate lock before reading children: a waiting writer
            # must see any tasks committed by the previous lock holder.
            locked = await self.session.scalar(
                select(PlannerPlanORM.id)
                .where(PlannerPlanORM.id == plan_id)
                .with_for_update()
            )
            if locked is None:
                return None
        stmt = (
            select(PlannerPlanORM)
            .where(PlannerPlanORM.id == plan_id)
            .options(joinedload(PlannerPlanORM.tasks))
        )
        record = (await self.session.execute(stmt)).unique().scalar_one_or_none()
        return self._to_domain_model(record) if record else None

    async def add_plan(self, plan: PlanDomain) -> None:
        self.session.add(self._to_orm_model(plan))
        await self.session.flush()
        self.logger.debug(f"Inserted project plan: plan_id={plan.id}")

    async def update_plan(self, plan: PlanDomain) -> None:
        await self.session.merge(self._to_orm_model(plan))
        await self.session.flush()
        self.logger.debug(
            f"Updated project plan snapshot: plan_id={plan.id}, tasks={len(plan.tasks)}"
        )
