from datetime import date
from unittest.mock import AsyncMock, MagicMock, Mock
from uuid import uuid4

import pytest

from app.application.schemas.entities.project_planner import AddPlanTask
from app.application.services.project_planner.command.edit_plan import (
    AddPlanTaskService,
)
from app.application.services.project_planner.command.planner_launcher import (
    ProjectPlannerLauncher,
)
from app.application.services.project_planner.command.submit_plan import (
    SubmitPlanResult,
)
from app.domain.entities.inspect import InspectStatus
from app.domain.exceptions.project_planner import PlanFrozenError, PlanNotFoundError
from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext
from app.domain.value_objects.date_interval import DateInterval


@pytest.mark.asyncio
async def test_planner_transactions_and_result():
    uow = MagicMock()
    uow.__aenter__.return_value = uow
    for name in ("project_planner", "inspect", "message", "chat", "commit"):
        setattr(uow, name, AsyncMock())
    logger = Mock()
    ctx = LaunchContext(uuid4(), uuid4(), uuid4(), uuid4(), uuid4(), [])
    await ProjectPlannerLauncher(uow, logger).prepare(ctx)
    uow.commit.assert_not_awaited()
    uow.__aenter__.assert_not_awaited()
    plan = uow.project_planner.add_plan.await_args.args[0]
    inspect = uow.inspect.start.await_args.args[0]
    assert inspect.status == InspectStatus.COMPLETED
    period = DateInterval(date(2028, 1, 1), date(2028, 1, 8))
    uow.project_planner.get_plan.return_value = plan.set_interval(period)
    uow.inspect.get_by_message.return_value = inspect
    data = AddPlanTask(content="Тест", interval=period)
    add = AddPlanTaskService(uow, logger)
    with pytest.raises(PlanNotFoundError):
        await add(plan.chat_id, uuid4(), plan.id, data)
    uow.commit.assert_not_awaited()
    read = await add(plan.chat_id, plan.message_id, plan.id, data)
    assert read.summary.remaining_days == 0
    uow.project_planner.get_plan.assert_awaited_with(plan.id, for_update=True)
    uow.commit.assert_awaited_once()
    uow.project_planner.get_plan.return_value = (
        uow.project_planner.update_plan.await_args.args[0]
    )
    uow.inspect.get_by_message.return_value = inspect
    result = await SubmitPlanResult(uow, logger)(plan.chat_id, plan.message_id, plan.id)
    assert "Конфликтов: 0" in result.assistant_message.content
    assert result.user_message.content == "Вернуть в чат"
    assert result.user_message.created_at < result.assistant_message.created_at
    with pytest.raises(PlanFrozenError):
        await add(plan.chat_id, plan.message_id, plan.id, data)
    with pytest.raises(PlanFrozenError):
        await SubmitPlanResult(uow, logger)(plan.chat_id, plan.message_id, plan.id)
    assert uow.message.add.await_count == 2
    assert uow.message.add.await_args.args[0].payload["summary"]["remaining_days"] == 0
    assert uow.commit.await_count == 2
