import type { Claim, Evidence, Fragment, Uuid } from "../model/types";

interface BoardSlices {
  claims: Record<Uuid, Claim>;
  evidence: Record<Uuid, Evidence>;
  fragments: Record<Uuid, Fragment>;
}

export interface ClaimWithEvidence {
  claim: Claim;
  evidence: Evidence[];
}

export const selectClaimsWithEvidence = ({
  claims,
  evidence,
  fragments,
}: BoardSlices): ClaimWithEvidence[] => {
  const byClaim = new Map<Uuid, Evidence[]>();
  for (const item of Object.values(evidence)) {
    const list = byClaim.get(item.claim_id);
    if (list) list.push(item);
    else byClaim.set(item.claim_id, [item]);
  }

  const order = (claim: Claim) =>
    fragments[claim.fragment_id]?.order ?? Number.MAX_SAFE_INTEGER;

  return Object.values(claims)
    .sort((a, b) => order(a) - order(b) || a.start - b.start)
    .map((claim) => ({
      claim,
      evidence: (byClaim.get(claim.id) ?? []).sort(
        (a, b) => b.confidence - a.confidence,
      ),
    }));
};
