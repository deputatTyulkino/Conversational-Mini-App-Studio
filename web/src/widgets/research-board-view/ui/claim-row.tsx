import { getClaimTone } from "../../../entities/research-board/lib/claim-tone";
import { getLinkTone } from "../../../entities/research-board/lib/link-tone";
import type { ClaimWithEvidence } from "../../../entities/research-board/lib/selectors";
import type {
  Claim,
  Fragment,
  Source,
  Uuid,
} from "../../../entities/research-board/model/types";
import type { ReviewStatus } from "../../../features/review-research-board/model/use-board-action";

import { cn } from "../../../shared/lib/cn";
import { ClaimCard } from "./claim-card";
import { EvidenceCard } from "./evidence-card";
import { LinkArrow } from "./link-arrow";

interface ClaimRowProps {
  item: ClaimWithEvidence;
  fragments: Record<Uuid, Fragment>;
  sources: Record<Uuid, Source>;
  readOnly: boolean;
  onDeleteClaim: (claim: Claim) => void;
  onReview: (evidenceId: Uuid, status: ReviewStatus) => void;
}

export function ClaimRow({
  item,
  fragments,
  sources,
  readOnly,
  onDeleteClaim,
  onReview,
}: ClaimRowProps) {
  const hasLinks = item.evidence.length > 0;
  const tone = getClaimTone(item.evidence);

  return (
    <article
      id={`claim-${item.claim.id}`}
      tabIndex={-1}
      aria-labelledby={`claim-text-${item.claim.id}`}
      className={cn(
        "grid gap-3 rounded-xl border bg-muted/30 p-3 outline-none focus-visible:ring-2 focus-visible:ring-ring",
        hasLinks &&
          "xl:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] xl:items-center",
      )}
    >
      <ClaimCard
        claim={item.claim}
        tone={tone}
        readOnly={readOnly}
        onDelete={() => onDeleteClaim(item.claim)}
      />

      {hasLinks && (
        <ul
          role="list"
          aria-label="Связи утверждения"
          className="grid min-w-0 gap-3"
        >
          {item.evidence.map((evidence) => {
            const fragment = fragments[evidence.fragment_id];
            return (
              <li
                key={evidence.id}
                className="flex min-w-0 flex-col xl:flex-row xl:items-center"
              >
                <LinkArrow tone={getLinkTone(evidence)} />
                <EvidenceCard
                  evidence={evidence}
                  fragment={fragment}
                  sourceName={
                    fragment ? sources[fragment.source_id]?.name : undefined
                  }
                  readOnly={readOnly}
                  onReview={(status) => onReview(evidence.id, status)}
                />
              </li>
            );
          })}
        </ul>
      )}
    </article>
  );
}
