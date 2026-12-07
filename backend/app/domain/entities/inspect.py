from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from app.domain.common import utcnow
from app.domain.exceptions.inspect import InspectStateError


class InspectStatus(StrEnum):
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
    status: InspectStatus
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

    @classmethod
    def start_process(
        cls,
        id: UUID,
        chat_id: UUID,
        message_id: UUID,
        status: InspectStatus,
        route_method: RouteMethod,
        route_confidence: float | None = None,
        app_id: str | None = None,
        instance_id: UUID | None = None,
    ) -> "InspectDomain":
        return cls(
            id=id,
            chat_id=chat_id,
            message_id=message_id,
            status=status,
            route_method=route_method,
            route_confidence=route_confidence,
            app_id=app_id,
            instance_id=instance_id,
        )

    def record_validation(self, errors: list[dict[str, Any]]) -> None:
        self.validation_errors = errors
        self.validation_ok = not errors
        self.updated_at = utcnow()

    def complete(self, result: dict[str, Any]) -> None:
        if self.status is not InspectStatus.STARTED:
            raise InspectStateError(
                f"Cannot complete inspect in status {self.status.value}",
                action="complete",
                status=self.status.value,
            )
        self.result = result
        self.status = InspectStatus.COMPLETED
        self.updated_at = utcnow()

    def record_submission(self, submitted: dict[str, Any]) -> None:
        if self.status is not InspectStatus.COMPLETED:
            raise InspectStateError(
                f"Cannot record submission for inspect in status {self.status.value}",
                action="record_submission",
                status=self.status.value,
            )
        self.result = {**(self.result or {}), "submitted": submitted}
        self.updated_at = utcnow()

    def fail(self, error: dict[str, Any] | None = None) -> None:
        if self.status in (InspectStatus.COMPLETED, InspectStatus.NO_MATCH):
            raise InspectStateError(
                f"Cannot fail inspect in status {self.status.value}",
                action="fail",
                status=self.status.value,
            )
        if error is not None:
            self.result = {**(self.result or {}), "error": error}
        self.status = InspectStatus.FAILED
        self.updated_at = utcnow()
