from collections.abc import Iterable

from .claim import Claim
from .enums import EvidenceRelation, ReviewStatus
from .evidence import Evidence


def find_unsupported_claims(
    claims: Iterable[Claim], evidence_items: Iterable[Evidence]
) -> list[Claim]:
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
