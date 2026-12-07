from collections import defaultdict
from uuid import UUID

from app.application.schemas.entities.research_board import ResearchBoardSummaryRead
from app.application.schemas.entities.research_board_payloads import (
    ResearchBoardResultClaim,
    ResearchBoardResultEvidence,
    ResearchBoardResultPayload,
)
from app.domain.entities.research_board.board import BoardSnapshot
from app.domain.entities.research_board.enums import ReviewStatus
from app.domain.entities.research_board.evidence import EvidenceDomain
from app.domain.entities.research_board.services import claim_verdicts

RESULT_QUOTE_LIMIT = 300


def build_result_text(summary: ResearchBoardSummaryRead) -> str:
    lines = [
        "Сводка по Research Board",
        f"Утверждений: {summary.claims_total}",
        f"Подтверждены: {summary.claims_supported}",
        f"Противоречат источникам: {summary.claims_contradicted}",
    ]
    if summary.claims_mixed:
        lines.append(f"Есть и подтверждения, и противоречия: {summary.claims_mixed}")
    lines.append(f"Без подтверждений: {summary.claims_unsupported}")
    if summary.evidence_unreviewed:
        lines.append(f"Непроверенных связей: {summary.evidence_unreviewed}")
    return "\n".join(lines)


def build_result_payload(
    snapshot: BoardSnapshot, summary: ResearchBoardSummaryRead
) -> ResearchBoardResultPayload:
    verdicts = claim_verdicts(snapshot.claims, snapshot.evidence)
    fragments = {fragment.id: fragment for fragment in snapshot.fragments}
    source_names = {source.id: source.name for source in snapshot.sources}
    accepted: dict[UUID, list[EvidenceDomain]] = defaultdict(list)
    for item in snapshot.evidence:
        if item.status is ReviewStatus.ACCEPTED:
            accepted[item.claim_id].append(item)
    claims: list[ResearchBoardResultClaim] = []
    for claim in snapshot.claims:
        evidence: list[ResearchBoardResultEvidence] = []
        for item in accepted.get(claim.id, []):
            fragment = fragments.get(item.fragment_id)
            if fragment is None:
                continue
            evidence.append(
                ResearchBoardResultEvidence(
                    relation=item.relation,
                    source_name=source_names.get(fragment.source_id, ""),
                    fragment_id=fragment.id,
                    quote=fragment.text[:RESULT_QUOTE_LIMIT],
                )
            )
        claims.append(
            ResearchBoardResultClaim(
                claim_id=claim.id,
                text=claim.text,
                verdict=verdicts[claim.id],
                evidence=evidence,
            )
        )
    return ResearchBoardResultPayload(
        board_id=snapshot.board.id,
        revision=snapshot.board.revision,
        summary=summary,
        claims=claims,
    )
