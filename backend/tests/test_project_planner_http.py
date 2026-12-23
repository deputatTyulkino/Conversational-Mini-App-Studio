import asyncio
import os
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.application.schemas.tool_router.tool_router_schema import RouteDecision
from app.infrastructure.db.config import engine, session_factory
from app.main import app


@pytest.mark.skipif(
    os.getenv("PLANNER_TEST_DATABASE_URL") != os.getenv("DATABASE_URL")
    or not os.getenv("PLANNER_TEST_DATABASE_URL"),
    reason="requires an isolated migrated PostgreSQL database",
)
@pytest.mark.asyncio
async def test_planner_http_lifecycle(monkeypatch):
    def route(_request):
        return RouteDecision(
            status="matched",
            app_id="project_planner",
            manifest_version="1.0.0",
            confidence=1,
        )

    monkeypatch.setattr(app.state, "tool_router", route, raising=False)
    monkeypatch.setattr(app.state, "session_factory", session_factory, raising=False)
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post("/api/chats", json={"title": "Planner test"})
            assert response.status_code == 201, response.text
            chat = response.json()["data"]["id"]
            messages = f"/api/chats/{chat}/messages/"
            response = await client.post(
                messages,
                json={"content": "План проекта", "client_message_id": str(uuid4())},
            )
            assert response.status_code == 201, response.text
            exchange = response.json()["data"]
            assistant = exchange["assistant_message"]
            plan = assistant["inspect_payload"]["instance_id"]
            path = f"{messages}{assistant['id']}/project-planner/{plan}"
            assert (await client.get(path)).json()["data"]["summary"][
                "project_interval"
            ] is None
            interval = {"start": "2028-03-01", "end": "2028-03-07"}
            assert (
                await client.put(path + "/dates", json={"interval": interval})
            ).status_code == 200

            async def add(content):
                return await client.post(
                    path + "/tasks", json={"content": content, "interval": interval}
                )

            inserted = await asyncio.gather(add("A"), add("B"))
            assert all(response.status_code == 201 for response in inserted)
            current = (await client.get(path)).json()["data"]
            first, second = current["tasks"]
            assert second["predecessor_ids"] == [first["id"]]
            assert current["conflict_count"] == 1
            url = path + "/tasks/" + first["id"]
            cycle = await client.put(
                url,
                json={
                    "content": "цикл",
                    "interval": interval,
                    "predecessor_ids": [second["id"]],
                },
            )
            assert cycle.status_code == 422
            assert cycle.json()["error"]["code"] == "project_planner_dependency_cycle"
            move = await client.put(
                path + "/tasks/" + second["id"],
                json={
                    "content": "B",
                    "interval": {"start": "2028-03-08", "end": "2028-03-10"},
                    "predecessor_ids": [first["id"]],
                },
            )
            assert move.json()["data"]["summary"]["remaining_days"] == -3
            submitted = await client.post(path + "/result")
            assert submitted.status_code == 201, submitted.text
            exchange_result = submitted.json()["data"]
            result = exchange_result["assistant_message"]["planner_result"]
            assert exchange_result["user_message"]["content"] == "Вернуть в чат"
            assert (await client.get(path)).json()["data"]["is_frozen"]
            assert (await client.post(path + "/result")).status_code == 409
            assert (await add("C")).status_code == 409
            assert result["conflict_count"] == 1
            history = (await client.get(messages)).json()["data"]["items"]
            assert (
                next(m for m in history if m["id"] == assistant["id"])[
                    "inspect_payload"
                ]["instance_id"]
                == plan
            )
            assert (
                next(
                    m
                    for m in history
                    if m["id"] == exchange_result["assistant_message"]["id"]
                )["planner_result"]
                == result
            )
            assert (
                await client.get(path.replace(assistant["id"], str(uuid4())))
            ).status_code == 404
            edit = await client.patch(
                messages + exchange["user_message"]["id"],
                json={"content": "Другой план"},
            )
            assert (
                edit.json()["data"]["assistant_message"]["inspect_payload"][
                    "instance_id"
                ]
                != plan
            )
    finally:
        await engine.dispose()
