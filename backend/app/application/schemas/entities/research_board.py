from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from app.application.schemas.common import InputSchema, PatchSchema, ReadSchema
from app.domain.entities.research_board.enums import (
    BoardStatus,
    EvidenceRelation,
    Origin,
    ReviewStatus,
    SourceKind,
    SourceRole,
)
from pydantic import Field, StringConstraints, model_validator

RESEARCH_BOARD_APP_ID: Literal["research_board"] = "research_board"
MAX_RESEARCH_SOURCES = 5
MAX_CLAIM_TEXT_LENGTH = 2000

ClaimText = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=MAX_CLAIM_TEXT_LENGTH
    ),
]


class ResearchBoardSourceParam(InputSchema):
    attachment_id: UUID
    role: SourceRole


class ResearchBoardRunParams(InputSchema):
    sources: list[ResearchBoardSourceParam] = Field(
        min_length=1, max_length=MAX_RESEARCH_SOURCES
    )

    @model_validator(mode="after")
    def _validate_sources(self) -> Self:
        mains = [item for item in self.sources if item.role is SourceRole.MAIN]
        if len(mains) != 1:
            raise ValueError("Нужен ровно один основной файл")
        ids = [item.attachment_id for item in self.sources]
        if len(ids) != len(set(ids)):
            raise ValueError("Файлы не должны повторяться")
        return self


class ResearchBoardMetaRead(ReadSchema):
    app_id: Literal["research_board"] = RESEARCH_BOARD_APP_ID
    board_id: UUID
    chat_id: UUID
    message_id: UUID
    revision: int = Field(ge=1)
    status: BoardStatus
    is_frozen: bool
    created_at: datetime
    updated_at: datetime


class ResearchBoardSummaryRead(ReadSchema):
    sources_total: int = Field(ge=0)
    claims_proposed: int = Field(ge=0)
    claims_accepted: int = Field(ge=0)
    evidence_supports: int = Field(ge=0)
    evidence_contradicts: int = Field(ge=0)
    unsupported_claims: int = Field(ge=0)


class ResearchSourceRead(ReadSchema):
    id: UUID
    role: SourceRole
    kind: SourceKind
    name: str
    attachment_id: UUID | None = None
    url: str | None = None


class ResearchFragmentRead(ReadSchema):
    id: UUID
    source_id: UUID
    order: int
    paragraph_index: int
    start: int
    end: int
    text: str
    page: int | None = None


class ResearchClaimRead(ReadSchema):
    id: UUID
    text: str
    origin: Origin
    status: ReviewStatus
    fragment_id: UUID | None = None
    start: int | None = None
    end: int | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    produced_by: str | None = None
    created_at: datetime


class ResearchEvidenceRead(ReadSchema):
    id: UUID
    claim_id: UUID
    fragment_id: UUID
    relation: EvidenceRelation
    origin: Origin
    status: ReviewStatus
    confidence: float | None = Field(default=None, ge=0, le=1)
    scores: dict[str, float] = Field(default_factory=dict)
    produced_by: str | None = None
    created_at: datetime


class ResearchBoardRead(ReadSchema):
    meta: ResearchBoardMetaRead
    summary: ResearchBoardSummaryRead
    unsupported_claim_ids: list[UUID] = Field(default_factory=list)
    sources: list[ResearchSourceRead] = Field(default_factory=list)
    fragments: list[ResearchFragmentRead] = Field(default_factory=list)
    claims: list[ResearchClaimRead] = Field(default_factory=list)
    evidence: list[ResearchEvidenceRead] = Field(default_factory=list)


class ResearchBoardRefRead(ReadSchema):
    app_id: Literal["research_board"] = RESEARCH_BOARD_APP_ID
    board_id: UUID
    revision: int = Field(ge=1)
    status: BoardStatus
    is_frozen: bool
    summary: ResearchBoardSummaryRead | None = None


class BoardCommand(InputSchema):
    expected_revision: int = Field(ge=1)


class AddClaimRequest(BoardCommand):
    text: ClaimText
    fragment_id: UUID | None = None
    start: int | None = Field(default=None, ge=0)
    end: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def _validate_span(self) -> Self:
        if (self.start is None) != (self.end is None):
            raise ValueError("start и end передаются вместе")
        if self.start is not None:
            if self.fragment_id is None:
                raise ValueError("Для start и end нужен fragment_id")
            if self.end and self.end <= self.start:
                raise ValueError("end должен быть больше start")
        return self


class UpdateClaimRequest(PatchSchema, BoardCommand):
    non_nullable_fields = frozenset({"text"})

    text: ClaimText | None = None

    @model_validator(mode="after")
    def _validate_changes(self) -> Self:
        if not self.model_fields_set - {"expected_revision"}:
            raise ValueError("Нужно передать хотя бы одно изменяемое поле")
        return self


class LinkEvidenceRequest(BoardCommand):
    claim_id: UUID
    fragment_id: UUID
    relation: EvidenceRelation


class ReviewRequest(BoardCommand):
    status: Literal[ReviewStatus.ACCEPTED, ReviewStatus.REJECTED]


class ResearchBoardRevisionRead(ReadSchema):
    board_id: UUID
    revision: int = Field(ge=1)


class ResearchClaimMutationRead(ReadSchema):
    revision: int = Field(ge=1)
    claim: ResearchClaimRead


class ResearchEvidenceMutationRead(ReadSchema):
    revision: int = Field(ge=1)
    evidence: ResearchEvidenceRead
