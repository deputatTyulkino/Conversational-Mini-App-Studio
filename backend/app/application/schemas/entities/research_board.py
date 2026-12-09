from collections import Counter
from collections.abc import Sequence
from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from app.application.schemas.common import InputSchema, PatchSchema, ReadSchema
from app.domain.entities.common import APP_IDS
from app.domain.entities.research_board.board import BoardSnapshot
from app.domain.entities.research_board.claim import ClaimDomain
from app.domain.entities.research_board.enums import (
    BoardStatus,
    EvidenceRelation,
    Origin,
    ReviewStatus,
    SourceKind,
    SourceRole,
)
from app.domain.entities.research_board.evidence import EvidenceDomain
from app.domain.entities.research_board.fragment import FragmentDomain
from app.domain.entities.research_board.services import (
    ClaimVerdict,
    claim_verdicts,
    find_unsupported_claims,
)
from app.domain.entities.research_board.source import SourceDomain
from pydantic import Field, StringConstraints, model_validator

MAX_RESEARCH_SOURCES = 10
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
    app_id: APP_IDS = APP_IDS.RESEARCH_BOARD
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
    claims_total: int = Field(ge=0)
    claims_supported: int = Field(ge=0)
    claims_contradicted: int = Field(ge=0)
    claims_mixed: int = Field(ge=0)
    claims_unsupported: int = Field(ge=0)
    evidence_supports: int = Field(ge=0)
    evidence_contradicts: int = Field(ge=0)
    evidence_unreviewed: int = Field(ge=0)

    @classmethod
    def build(
        cls,
        sources: Sequence[SourceDomain],
        claims: Sequence[ClaimDomain],
        evidence: Sequence[EvidenceDomain],
    ) -> Self:
        counts = Counter(claim_verdicts(claims, evidence).values())
        accepted = [e for e in evidence if e.status is ReviewStatus.ACCEPTED]
        return cls(
            sources_total=len(sources),
            claims_total=len(claims),
            claims_supported=counts[ClaimVerdict.SUPPORTED],
            claims_contradicted=counts[ClaimVerdict.CONTRADICTED],
            claims_mixed=counts[ClaimVerdict.MIXED],
            claims_unsupported=counts[ClaimVerdict.UNSUPPORTED],
            evidence_supports=sum(
                1 for e in accepted if e.relation is EvidenceRelation.SUPPORTS
            ),
            evidence_contradicts=sum(
                1 for e in accepted if e.relation is EvidenceRelation.CONTRADICTS
            ),
            evidence_unreviewed=sum(
                1 for e in evidence if e.status is ReviewStatus.PROPOSED
            ),
        )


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

    @classmethod
    def build(cls, snapshot: BoardSnapshot) -> Self:
        unsupported_claims = find_unsupported_claims(snapshot.claims, snapshot.evidence)
        board = snapshot.board
        return cls(
            meta=ResearchBoardMetaRead(
                board_id=board.id,
                chat_id=board.chat_id,
                message_id=board.message_id,
                revision=board.revision,
                status=board.status,
                is_frozen=board.is_frozen,
                updated_at=board.updated_at,
                created_at=board.created_at,
            ),
            summary=ResearchBoardSummaryRead.build(
                snapshot.sources,
                snapshot.claims,
                snapshot.evidence,
            ),
            unsupported_claim_ids=[c.id for c in unsupported_claims],
            sources=[ResearchSourceRead.model_validate(s) for s in snapshot.sources],
            fragments=[
                ResearchFragmentRead.model_validate(f) for f in snapshot.fragments
            ],
            claims=[ResearchClaimRead.model_validate(c) for c in snapshot.claims],
            evidence=[
                ResearchEvidenceRead.model_validate(e) for e in snapshot.evidence
            ],
        )


class ResearchBoardRefRead(ReadSchema):
    app_id: APP_IDS = APP_IDS.RESEARCH_BOARD
    board_id: UUID
    revision: int = Field(ge=1)
    status: BoardStatus
    is_frozen: bool


class BoardCommand(InputSchema):
    expected_revision: int = Field(ge=1)


class AddClaimRequest(BoardCommand):
    text: ClaimText
    fragment_id: UUID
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


class DeleteClaimCommand(BoardCommand):
    confirmed: bool = False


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

    @classmethod
    def build(cls, revision: int, claim: ClaimDomain) -> "ResearchClaimMutationRead":
        return cls(revision=revision, claim=ResearchClaimRead.model_validate(claim))


class ResearchClaimCreatedRead(ReadSchema):
    revision: int = Field(ge=1)
    claim: ResearchClaimRead
    evidence: list[ResearchEvidenceRead] = Field(default_factory=list)
    fragments: list[ResearchFragmentRead] = Field(default_factory=list)

    @classmethod
    def build(
        cls,
        revision: int,
        claim: ClaimDomain,
        evidence: Sequence[EvidenceDomain],
        fragments: Sequence[FragmentDomain],
    ) -> "ResearchClaimCreatedRead":
        return cls(
            revision=revision,
            claim=ResearchClaimRead.model_validate(claim),
            evidence=[ResearchEvidenceRead.model_validate(item) for item in evidence],
            fragments=[ResearchFragmentRead.model_validate(item) for item in fragments],
        )


class ResearchEvidenceMutationRead(ReadSchema):
    revision: int = Field(ge=1)
    evidence: ResearchEvidenceRead

    @classmethod
    def build(
        cls, revision: int, evidence: EvidenceDomain
    ) -> "ResearchEvidenceMutationRead":
        return cls(
            revision=revision, evidence=ResearchEvidenceRead.model_validate(evidence)
        )
