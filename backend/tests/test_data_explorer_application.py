from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.application.schemas.entities.data_explorer import DataExplorerViewRequest
from app.application.schemas.entities.message import MessageCreate, MessageUpdate
from app.application.schemas.tool_router.tool_router_schema import (
    RouteDecision,
    RouteStatus,
)
from app.application.services.data_explorer.command.data_explorer_launcher import (
    DataExplorerLauncher,
)
from app.application.services.data_explorer.command.fail_data_explorer import (
    FailDataExplorer,
)
from app.application.services.data_explorer.command.process_data_explorer import (
    ProcessDataExplorer,
)
from app.application.services.data_explorer.command.run_data_explorer import (
    RunDataExplorer,
)
from app.application.services.data_explorer.queries.get_data_explorer import (
    GetDataExplorer,
)
from app.application.services.messages.command.create_message import (
    CreateMessageService,
)
from app.application.services.messages.command.update_message import (
    UpdateMessageService,
)
from app.domain.entities.attachment import AttachmentDomain
from app.domain.entities.chat import ChatDomain
from app.domain.entities.common import APP_IDS
from app.domain.entities.data_explorer.table import Column, ColumnType, Table
from app.domain.entities.inspect import InspectStatus
from app.domain.entities.message import MessageRole
from app.domain.exceptions.analysis import InvalidAppParamsError
from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext


@pytest.fixture
def launch():
    ctx = LaunchContext(
        uuid4(), uuid4(), uuid4(), uuid4(), uuid4(), [uuid4()], "data_explorer"
    )
    uow = MagicMock()
    uow.__aenter__.return_value = uow
    uow.commit = AsyncMock()
    uow.inspect = AsyncMock()
    uow.data_explorer = AsyncMock()
    uow.attachment = AsyncMock()
    uow.attachment.get.return_value = SimpleNamespace(
        chat_id=ctx.chat_id,
        message_id=ctx.user_message_id,
        extension=".CSV",
        relative_path="file.csv",
    )
    return ctx, uow


@pytest.mark.asyncio
async def test_csv_lifecycle(launch):
    ctx, uow = launch
    queue = AsyncMock()
    fail = FailDataExplorer(uow, Mock())
    launcher = DataExplorerLauncher(RunDataExplorer(uow, Mock()), queue, fail, Mock())
    await launcher.prepare(ctx)
    run = uow.inspect.start.await_args.args[0]
    assert run.status == InspectStatus.STARTED
    queue.execute.assert_not_awaited()
    uow.commit.assert_not_awaited()
    uow.__aenter__.assert_not_awaited()
    uow.inspect.get.return_value = run
    uow.inspect.get_for_update.return_value = run
    uow.inspect.list_by_instance_ids.return_value = {ctx.instance_id: run}
    query = GetDataExplorer(uow, Mock())
    assert (await query(ctx.chat_id, ctx.instance_id)).view is None
    await launcher.start(ctx)
    queue.execute.assert_awaited_once_with(ctx)

    async def chunks():
        yield b"sales\n"
        yield b"42"

    storage = AsyncMock()
    storage.open_stream.return_value = chunks()
    reader = Mock()
    reader.read.return_value = Table((Column("sales", ColumnType.NUMBER),), ((42,),))
    process = ProcessDataExplorer(uow, storage, reader, fail, Mock())
    await process(ctx)
    await process(ctx)
    reader.read.assert_called_once_with(b"sales\n42")
    uow.data_explorer.add_dataset.assert_awaited_once()
    uow.commit.assert_awaited_once()
    assert run.status == InspectStatus.COMPLETED
    uow.data_explorer.get_dataset.return_value = (
        uow.data_explorer.add_dataset.await_args.args[0]
    )
    assert (await query(ctx.chat_id, ctx.instance_id)).view.rows == ((42,),)


@pytest.mark.asyncio
async def test_reject_json(launch):
    ctx, uow = launch
    uow.attachment.get.return_value.extension = "json"
    with pytest.raises(InvalidAppParamsError):
        await RunDataExplorer(uow, Mock())(ctx)
    assert uow.inspect.start.await_args.args[0].status == InspectStatus.FAILED
    uow.commit.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["enqueue", "storage"])
async def test_failed_launch_visible_to_polling(launch, failure):
    ctx, uow = launch
    await RunDataExplorer(uow, Mock())(ctx)
    run = uow.inspect.start.await_args.args[0]
    uow.inspect.get.return_value = run
    uow.inspect.get_for_update.return_value = run
    fail = FailDataExplorer(uow, Mock())
    if failure == "enqueue":
        queue = AsyncMock()
        queue.execute.side_effect = RuntimeError()
        await DataExplorerLauncher(
            RunDataExplorer(uow, Mock()), queue, fail, Mock()
        ).start(ctx)
    else:
        storage = AsyncMock()
        storage.open_stream.side_effect = OSError()
        await ProcessDataExplorer(uow, storage, Mock(), fail, Mock())(ctx)
    uow.inspect.list_by_instance_ids.return_value = {ctx.instance_id: run}
    result = await GetDataExplorer(uow, Mock())(ctx.chat_id, ctx.instance_id)
    assert result.status == InspectStatus.FAILED
    assert result.error
    uow.data_explorer.add_dataset.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("editing", [False, True])
async def test_message_dispatch_commits_before_start(launch, editing):
    ctx, uow = launch
    chat = ChatDomain.create()
    attachment = AttachmentDomain.create(
        "sample.csv", "sample.csv", "csv", "sample.csv", 10
    )
    router = Mock(
        return_value=RouteDecision(
            status=RouteStatus.MATCHED,
            app_id=APP_IDS.DATA_EXPLORER,
            manifest_version="1.0.0",
            confidence=1,
        )
    )
    uow.chat = AsyncMock()
    uow.chat.get.return_value = chat
    uow.message = AsyncMock()
    board = AsyncMock()
    board.app_id = "research_board"
    explorer = AsyncMock()
    explorer.app_id = ctx.app_id
    order = Mock()
    order.attach_mock(explorer.prepare, "prepare")
    order.attach_mock(uow.commit, "commit")
    order.attach_mock(explorer.start, "start")
    data = {"content": "открой CSV", "attachment_ids": [attachment.id]}
    if editing:
        message = chat.add_message(role=MessageRole.USER, content="таблица")
        message.replace_attachments([attachment])
        uow.message.get.return_value = message
        uow.attachment.attach_to_message.return_value = []
        service = UpdateMessageService(
            uow, Mock(), router, AsyncMock(), board, explorer
        )
        result = await service(chat.id, message.id, MessageUpdate(**data))
    else:
        uow.attachment.attach_to_message.return_value = [attachment]
        service = CreateMessageService(uow, Mock(), router, board, explorer)
        result = await service(
            chat.id, MessageCreate(client_message_id=uuid4(), **data)
        )
    launched = explorer.prepare.await_args.args[0]
    assert launched.attachment_ids == [attachment.id]
    assert result.assistant_message.inspect_payload.instance_id == launched.instance_id
    assert [item[0] for item in order.mock_calls] == ["prepare", "commit", "start"]
    board.prepare.assert_not_awaited()


def test_data_explorer_view_request_from_json():
    request = DataExplorerViewRequest.model_validate(
        {
            "filters": [{"column": "sales", "minimum": 2, "maximum": 3}],
            "chart": {"x": "sales", "y": "sales"},
        }
    )
    table = Table((Column("sales", ColumnType.NUMBER),), ((1,), (2,)))
    view = request.to_settings().apply(table)
    assert view.rows == ((2,),)
    assert view.points == ((2, 2),)
    with pytest.raises(ValidationError):
        DataExplorerViewRequest.model_validate(
            {"filters": [{"column": "sales", "minimum": 3, "maximum": 2}]}
        )


@pytest.mark.asyncio
async def test_submit_and_continue_dataset_snapshot(launch):
    from app.application.schemas.entities.data_explorer import DatasetScenario
    from app.application.services.data_explorer.command.submit_result import (
        SubmitDatasetResult,
    )
    from app.application.services.messages.dataset_followup import dataset_followup
    from app.domain.entities.message import MessageDomain

    ctx, uow = launch
    table = Table(
        (Column("Регион", ColumnType.TEXT), Column("Выручка", ColumnType.NUMBER)),
        (("Урал", 100), ("Урал", 200), ("Юг", 50)),
    )
    uow.inspect.list_by_instance_ids.return_value = {
        ctx.instance_id: SimpleNamespace(
            id=uuid4(),
            chat_id=ctx.chat_id,
            message_id=ctx.assistant_message_id,
            app_id="data_explorer",
            status=InspectStatus.COMPLETED,
        )
    }
    uow.data_explorer.get_dataset.return_value = SimpleNamespace(table=table)
    uow.message = AsyncMock()
    uow.chat = AsyncMock()
    scenario = DatasetScenario.model_validate(
        {
            "filters": [{"column": "Регион", "values": ["Урал"]}],
            "metric": "Выручка",
            "group": "Регион",
            "discount": 10,
        }
    )
    service = SubmitDatasetResult(GetDataExplorer(uow, Mock()), uow)
    exchange = await service(
        ctx.chat_id, ctx.assistant_message_id, ctx.instance_id, scenario
    )
    result = exchange.assistant_message.dataset_result
    assert exchange.user_message.role == MessageRole.USER
    assert result and (result.rows, result.total, result.adjusted, result.groups) == (
        2,
        300,
        270,
        {"Урал": 300},
    )
    assistant = uow.message.add.await_args.args[0]
    uow.message.list_by_chat.return_value = [assistant]
    chat = Mock()
    chat.id = ctx.chat_id
    chat.add_message.side_effect = lambda **kw: MessageDomain.create(
        chat_id=ctx.chat_id, **kw
    )
    follow = await dataset_followup(
        chat,
        MessageDomain.create(
            chat_id=ctx.chat_id, role=MessageRole.USER, content="А при 5%?"
        ),
        uow.message,
    )
    assert follow and follow.payload["adjusted"] == 285
    assert assistant.payload["adjusted"] == 270
    uow.commit.assert_awaited_once()
