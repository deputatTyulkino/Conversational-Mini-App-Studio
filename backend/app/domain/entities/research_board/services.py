from collections.abc import Iterable

from .claim import ClaimDomain
from .enums import EvidenceRelation, ReviewStatus
from .evidence import EvidenceDomain


def find_unsupported_claims(
    claims: Iterable[ClaimDomain], evidence_items: Iterable[EvidenceDomain]
) -> list[ClaimDomain]:
    supported = {
        item.claim_id
        for item in evidence_items
        if item.relation is EvidenceRelation.SUPPORTS
        and item.status is ReviewStatus.ACCEPTED
    }
    return [
        claim
        for claim in claims
        if claim.status is ReviewStatus.ACCEPTED and claim.id not in supported
    ]
