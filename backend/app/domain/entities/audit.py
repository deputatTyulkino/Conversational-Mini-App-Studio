import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from app.domain.common import utcnow
from app.domain.exceptions.audit import AuditValidationError


class AuditKind(StrEnum):
    CREATE = "create"
    REVIEW = "review"
    DELETE = "delete"
    BULK_CHANGE = "bulk_change"
    EXPORT = "export"


class AuditAction(StrEnum):
    CLAIM_CREATED = "claim_created"
    CLAIM_DELETED = "claim_deleted"
    EVIDENCE_ACCEPTED = "evidence_accepted"
    EVIDENCE_REJECTED = "evidence_rejected"
    RESULT_SUBMITTED = "result_submitted"


@dataclass(frozen=True)
class AuditDomain:
    id: UUID
    app_id: str
    kind: AuditKind
    action: str
    actor: str
    requires_confirmation: bool
    confirmed: bool
    chat_id: UUID
    inspect_id: UUID | None = None
    instance_id: UUID | None = None
    revision: int | None = None
    details: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utcnow)

    @classmethod
    def build(
        cls,
        app_id: str,
        kind: AuditKind,
        action: str,
        actor: str,
        requires_confirmation: bool,
        confirmed: bool,
        chat_id: UUID,
        details: dict[str, Any],
        inspect_id: UUID | None = None,
        instance_id: UUID | None = None,
        revision: int | None = None,
    ) -> "AuditDomain":
        return cls(
            id=uuid.uuid4(),
            app_id=app_id,
            kind=kind,
            action=action,
            actor=actor,
            requires_confirmation=requires_confirmation,
            confirmed=confirmed,
            chat_id=chat_id,
            inspect_id=inspect_id,
            instance_id=instance_id,
            revision=revision,
            details=details,
        )

    def __post_init__(self) -> None:
        if not self.action.strip():
            raise AuditValidationError("Audit action must not be empty", field="action")
        if not self.actor.strip():
            raise AuditValidationError("Audit actor must not be empty", field="actor")
        if self.revision is not None and self.revision < 1:
            raise AuditValidationError(
                "Audit revision must be positive",
                field="revision",
                revision=self.revision,
            )
        if self.confirmed and not self.requires_confirmation:
            raise AuditValidationError(
                "Confirmation is not required for this action", field="confirmed"
            )
