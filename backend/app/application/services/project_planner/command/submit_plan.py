from uuid import UUID

from app.application.schemas.entities.message import MessageRead, to_message_read
from app.application.schemas.entities.project_planner import PlanRead
from app.application.services.project_planner.common import BasePlannerService
from app.domain.entities.message import MessageDomain, MessageRole
from app.domain.exceptions.inspect import InspectNotFoundError
from app.domain.exceptions.project_planner import InvalidPlanError


class SubmitPlanResult(BasePlannerService):
    async def __call__(
        self, chat_id: UUID, message_id: UUID, plan_id: UUID
    ) -> MessageRead:
        async with self.uow as uow:
            plan = await self.get_plan(chat_id, message_id, plan_id, for_update=True)
            if plan.interval is None:
                raise InvalidPlanError("Сначала задайте даты проекта")
            inspect = await uow.inspect.get_by_message(message_id)
            if inspect is None or inspect.instance_id != plan_id:
                raise InspectNotFoundError(message_id=str(message_id))
            read = PlanRead.from_plan(plan)
            days = read.summary.remaining_days
            if days is None:
                timing = "Пока нет задач."
            elif days < 0:
                timing = f"Опоздание в днях: {-days}."
            else:
                timing = f"Запас в днях: {days}."
            result = read.model_dump(mode="json", exclude={"tasks"})
            message = MessageDomain.create(
                chat_id=chat_id,
                role=MessageRole.ASSISTANT,
                content=f"План проекта: {plan.interval.start:%d.%m.%Y} — {plan.interval.end:%d.%m.%Y}. Конфликтов: {read.conflict_count}. {timing}",
                payload={"type": "project_planner_result", **result},
            )
            await uow.message.add(message)
            await uow.chat.touch(chat_id)
            inspect.record_submission({"message_id": str(message.id), **result})
            await uow.inspect.update(inspect)
            await uow.commit()
        self.logger.info(
            f"Submitted project plan: plan_id={plan_id}, message_id={message.id}"
        )
        return to_message_read(message)
