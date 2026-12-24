from unittest.mock import AsyncMock, MagicMock, Mock
from uuid import uuid4

import pytest
from app.application.services.data_explorer.queries.get_data_explorer import (
    GetDataExplorer,
)
from app.domain.entities.data_explorer.dataset import DatasetDomain
from app.domain.entities.data_explorer.table import Column, ColumnType, Table
from app.domain.entities.inspect import InspectDomain, InspectStatus, RouteMethod
from app.infrastructure.dependencies.entities.data_explorer import (
    get_data_explorer_query,
)
from app.infrastructure.dependencies.uow.uow_depends import get_uow
from app.main import app
from httpx import ASGITransport, AsyncClient


@pytest.mark.asyncio
async def test_poll_filter_and_scope_data_explorer(monkeypatch):
    chat_id, message_id, dataset_id = uuid4(), uuid4(), uuid4()
    run = InspectDomain.start_process(
        uuid4(),
        chat_id,
        message_id,
        InspectStatus.STARTED,
        RouteMethod.MODEL,
        app_id="data_explorer",
        instance_id=dataset_id,
    )
    uow = MagicMock()
    uow.__aenter__.return_value = uow
    uow.message = AsyncMock()
    uow.chat = AsyncMock()
    uow.commit = AsyncMock()
    monkeypatch.setitem(app.dependency_overrides, get_uow, lambda: uow)
    uow.inspect = AsyncMock()
    uow.inspect.list_by_instance_ids.return_value = {dataset_id: run}
    uow.data_explorer = AsyncMock()
    table = Table((Column("sales", ColumnType.NUMBER),), ((1,), (2,)))
    uow.data_explorer.get_dataset.return_value = DatasetDomain(
        dataset_id, chat_id, message_id, uuid4(), table
    )
    monkeypatch.setitem(
        app.dependency_overrides,
        get_data_explorer_query,
        lambda: GetDataExplorer(uow, Mock()),
    )
    path = f"/api/chats/{chat_id}/messages/{message_id}/data-explorer/{dataset_id}"
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        pending = await client.get(path)
        assert pending.status_code == 200
        assert pending.json()["data"]["status"] == "started"
        run.complete({})
        full = await client.get(path)
        assert full.json()["data"]["view"]["rows"] == [[1], [2]]
        filtered = await client.post(
            path + "/view",
            json={
                "filters": [{"column": "sales", "minimum": 2, "maximum": 2}],
                "chart": {"x": "sales", "y": "sales"},
            },
        )
        assert filtered.status_code == 200
        assert filtered.json()["data"]["view"] == {"rows": [[2]], "points": [[2, 2]]}
        submitted = await client.post(
            path + "/result", json={"metric": "sales", "discount": 10}
        )
        assert submitted.status_code == 201, submitted.text
        exchange = submitted.json()["data"]
        assert exchange["user_message"]["role"] == "user"
        assert exchange["assistant_message"]["dataset_result"]["adjusted"] == 2.7
        for parent_id in (message_id, chat_id):
            missing = await client.get(path.replace(str(parent_id), str(uuid4())))
            assert missing.status_code == 404
            assert missing.json()["error"]["code"] == "inspect_not_found"
        invalid = await client.post(
            path + "/view", json={"chart": {"x": "missing", "y": "sales"}}
        )
        assert invalid.status_code == 422
        assert invalid.json()["error"]["code"] == "data_explorer_invalid_view"
