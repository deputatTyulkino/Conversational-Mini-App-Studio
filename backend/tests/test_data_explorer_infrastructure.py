from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from app.domain.entities.data_explorer.table import ColumnType
from app.domain.entities.inspect import InspectDomain, InspectStatus
from app.domain.exceptions.data_explorer import InvalidTableError
from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext
from app.infrastructure.adapters import data_explorer_file_process as queue
from app.infrastructure.adapters.csv_reader import CsvReader
from app.infrastructure.dependencies.storage.file_storage import get_tasks_file_storage
from app.infrastructure.dependencies.uow.uow_depends import get_tasks_uow
from app.infrastructure.taskiq.tasks.file_tasks import data_explorer_file_process
from taskiq import InMemoryBroker


def test_csv_types_and_quoted_cells():
    content = 'код,описание,цена,метка\r\n001,"а,б\nв",0,10\r\n002,,1.5,нет'.encode(
        "utf-8-sig"
    )
    table = CsvReader().read(content)
    assert [col.kind for col in table.columns] == [
        ColumnType.TEXT,
        ColumnType.TEXT,
        ColumnType.NUMBER,
        ColumnType.TEXT,
    ]
    assert table.rows == (("001", "а,б\nв", 0, "10"), ("002", None, 1.5, "нет"))


@pytest.mark.parametrize(
    "content", [b"", b"x,x\n1,2", b"x,y\n1", b'x\n"unclosed', b"\xff", b"x\n\x00"]
)
def test_invalid_csv(content):
    with pytest.raises(InvalidTableError):
        CsvReader().read(content)


@pytest.mark.asyncio
async def test_worker_resolves_dependencies_and_reads_csv(monkeypatch):
    broker = InMemoryBroker(await_inplace=True)
    broker.task(task_name=queue.CSV_TASK_NAME)(data_explorer_file_process.original_func)
    monkeypatch.setattr(queue, "broker", broker)
    ctx = LaunchContext(
        uuid4(), uuid4(), uuid4(), uuid4(), uuid4(), [uuid4()], "data_explorer"
    )
    inspect = InspectDomain.start_process(
        ctx.inspect_id,
        ctx.chat_id,
        ctx.assistant_message_id,
        InspectStatus.STARTED,
        ctx.route_method,
        app_id=ctx.app_id,
        instance_id=ctx.instance_id,
    )
    uow = MagicMock()
    uow.__aenter__.return_value = uow
    uow.inspect = AsyncMock()
    uow.inspect.get.return_value = inspect
    uow.inspect.get_for_update.return_value = inspect
    uow.attachment = AsyncMock()
    uow.attachment.get.return_value = SimpleNamespace(
        chat_id=ctx.chat_id, message_id=ctx.user_message_id, relative_path="data.csv"
    )
    uow.data_explorer = AsyncMock()
    uow.commit = AsyncMock()

    async def chunks():
        yield b"x\n2"

    storage = AsyncMock()
    storage.open_stream.return_value = chunks()
    broker.add_dependency_context({get_tasks_uow: uow, get_tasks_file_storage: storage})
    try:
        await queue.DataExplorerFileProcess().execute(ctx)
        dataset = uow.data_explorer.add_dataset.await_args.args[0]
        assert dataset.id == ctx.instance_id
        assert dataset.table.rows == ((2,),)
        assert inspect.status == InspectStatus.COMPLETED
        uow.commit.assert_awaited_once()
    finally:
        await broker.shutdown()
