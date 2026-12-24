from datetime import timedelta
from uuid import UUID

from app.application.schemas.entities.data_explorer import (
    DatasetResult,
    DatasetScenario,
)
from app.application.schemas.entities.message import SendMessageResponse
from app.application.services.data_explorer.queries.get_data_explorer import (
    GetDataExplorer,
)
from app.domain.entities.data_explorer.table import ColumnType
from app.domain.entities.data_explorer.view import NumberRange
from app.domain.entities.message import MAX_MESSAGE_LENGTH, MessageDomain, MessageRole
from app.domain.exceptions.data_explorer import InvalidViewError
from app.domain.interfaces.uow.uow_interface import IUnitOfWork


def result_text(result: DatasetResult) -> str:
    def number(value: float) -> str:
        return (
            f"{value:,.2f}".rstrip("0").rstrip(".").replace(",", " ").replace(".", ",")
        )

    scenario = result.scenario
    lines = ["Итог Data Explorer", f"Строк в выборке: {result.rows}."]
    for item in scenario.filters:
        selected = (
            f"{item.minimum} — {item.maximum}"
            if isinstance(item, NumberRange)
            else ", ".join(sorted(item.values))
        )
        lines.append(f"{item.column}: {selected}.")
    if scenario.metric:
        lines.append(f"Сумма по столбцу «{scenario.metric}»: {number(result.total)}.")
        if scenario.discount:
            lines.append(
                f"При скидке {scenario.discount}% для той же выборки: {number(result.adjusted)}. Разница: {number(result.adjusted - result.total)}."
            )
    if scenario.group:
        lines.append(
            f"Группировка по столбцу «{scenario.group}», групп: {len(result.groups)}."
        )
        for label, amount in sorted(result.groups.items(), key=lambda pair: -pair[1])[
            :3
        ]:
            lines.append(f"{label}: {number(amount)}.")
    text = "\n\n".join(lines)
    return (
        text
        if len(text) <= MAX_MESSAGE_LENGTH
        else text[: MAX_MESSAGE_LENGTH - 1] + "…"
    )


class SubmitDatasetResult:
    def __init__(self, query: GetDataExplorer, uow: IUnitOfWork):
        self.query = query
        self.uow = uow

    async def __call__(
        self,
        chat_id: UUID,
        message_id: UUID,
        dataset_id: UUID,
        scenario: DatasetScenario,
    ) -> SendMessageResponse:
        data = await self.query(chat_id, dataset_id, scenario, message_id=message_id)
        if data.view is None:
            raise InvalidViewError("Таблица ещё не готова")
        indexes = {col.name: i for i, col in enumerate(data.columns)}
        if scenario.group is not None and scenario.group not in indexes:
            raise InvalidViewError("Столбец группировки не найден")
        if scenario.metric is not None and (
            scenario.metric not in indexes
            or data.columns[indexes[scenario.metric]].kind != ColumnType.NUMBER
        ):
            raise InvalidViewError("Выберите числовой показатель")
        if scenario.discount and not scenario.metric:
            raise InvalidViewError("Для скидки нужен числовой показатель")
        groups = {}
        total = 0
        for row in data.view.rows:
            amount = (row[indexes[scenario.metric]] or 0) if scenario.metric else 1
            total += amount
            if scenario.group:
                key = row[indexes[scenario.group]]
                label = str(key) if key is not None else "—"
                groups[label] = groups.get(label, 0) + amount
        result = DatasetResult(
            dataset_id=dataset_id,
            message_id=message_id,
            scenario=scenario,
            rows=len(data.view.rows),
            total=total,
            adjusted=total * (1 - scenario.discount / 100),
            groups=groups,
        )
        user = MessageDomain.create(
            chat_id=chat_id, role=MessageRole.USER, content="Вернуть итог в чат"
        )
        assistant = MessageDomain.create(
            chat_id=chat_id,
            role=MessageRole.ASSISTANT,
            content=result_text(result),
            created_at=user.created_at + timedelta(milliseconds=1),
            payload={"type": "dataset_result", **result.model_dump(mode="json")},
        )
        async with self.uow as uow:
            await uow.message.add(user)
            await uow.message.add(assistant)
            await uow.chat.touch(chat_id)
            await uow.commit()
        return SendMessageResponse.build(None, user, assistant, None)
