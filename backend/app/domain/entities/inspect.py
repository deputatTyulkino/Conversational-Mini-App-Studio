from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from app.domain.common import utcnow
from app.domain.exceptions.app_run import AppRunStateError


class RunStatus(StrEnum):
    NO_MATCH = "no_match"
    STARTED = "started"
    COMPLETED = "completed"
    FAILED = "failed"


class RouteMethod(StrEnum):
    RULES = "rules"
    CLASSIFIER = "classifier"
    MODEL = "model"
    USER_CHOICE = "user_choice"


@dataclass
class InspectDomain:
    id: UUID
    chat_id: UUID
    message_id: UUID
    status: RunStatus
    route_method: RouteMethod
    route_confidence: float | None = None
    route_details: dict[str, Any] = field(default_factory=dict)
    app_id: str | None = None
    instance_id: UUID | None = None
    params: dict[str, Any] = field(default_factory=dict)
    validation_ok: bool | None = None
    validation_errors: list[dict[str, Any]] = field(default_factory=list)
    result: dict[str, Any] | None = None
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)

    def record_validation(self, errors: list[dict[str, Any]]) -> None:
        self.validation_errors = errors
        self.validation_ok = not errors
        self.updated_at = utcnow()

    def complete(self, result: dict[str, Any]) -> None:
        if self.status is not RunStatus.STARTED:
            raise AppRunStateError(f"Нельзя завершить запуск в статусе {self.status}")
        self.result = result
        self.status = RunStatus.COMPLETED
        self.updated_at = utcnow()

    def fail(self) -> None:
        if self.status in (RunStatus.COMPLETED, RunStatus.NO_MATCH):
            raise AppRunStateError(f"Нельзя провалить запуск в статусе {self.status}")
        self.status = RunStatus.FAILED
        self.updated_at = utcnow()
