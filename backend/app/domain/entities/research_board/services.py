from collections.abc import Iterable
from enum import StrEnum
from uuid import UUID

from app.domain.entities.research_board.claim import ClaimDomain
from app.domain.entities.research_board.enums import EvidenceRelation, ReviewStatus
from app.domain.entities.research_board.evidence import EvidenceDomain


class ClaimVerdict(StrEnum):
    SUPPORTED = "supported"
    CONTRADICTED = "contradicted"
    MIXED = "mixed"
    UNSUPPORTED = "unsupported"


def claim_verdicts(
    claims: Iterable[ClaimDomain], evidence_items: Iterable[EvidenceDomain]
) -> dict[UUID, ClaimVerdict]:
    supports: set[UUID] = set()
    contradicts: set[UUID] = set()
    for item in evidence_items:
        if item.status is not ReviewStatus.ACCEPTED:
            continue
        if item.relation is EvidenceRelation.SUPPORTS:
            supports.add(item.claim_id)
        else:
            contradicts.add(item.claim_id)
    verdicts: dict[UUID, ClaimVerdict] = {}
    for claim in claims:
        has_support = claim.id in supports
        has_contradiction = claim.id in contradicts
        if has_support and has_contradiction:
            verdicts[claim.id] = ClaimVerdict.MIXED
        elif has_support:
            verdicts[claim.id] = ClaimVerdict.SUPPORTED
        elif has_contradiction:
            verdicts[claim.id] = ClaimVerdict.CONTRADICTED
        else:
            verdicts[claim.id] = ClaimVerdict.UNSUPPORTED
    return verdicts


def find_unsupported_claims(
    claims: Iterable[ClaimDomain], evidence_items: Iterable[EvidenceDomain]
) -> list[ClaimDomain]:
    claims = list(claims)
    verdicts = claim_verdicts(claims, evidence_items)
    return [c for c in claims if verdicts[c.id] is ClaimVerdict.UNSUPPORTED]
