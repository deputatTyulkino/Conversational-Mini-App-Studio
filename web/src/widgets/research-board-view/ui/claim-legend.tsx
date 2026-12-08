import {
  CLAIM_TONE_STYLES,
  type ClaimTone,
} from "../../../entities/research-board/lib/claim-tone";
import { cn } from "../../../shared/lib/cn";

const ORDER: ClaimTone[] = [
  "supported",
  "contradicted",
  "mixed",
  "unsupported",
  "pending",
  "none",
];

export function ClaimLegend({ counts }: { counts: Record<ClaimTone, number> }) {
  const items = ORDER.filter((tone) => counts[tone] > 0);
  if (items.length === 0) return null;

  return (
    <ul
      role="list"
      aria-label="Легенда цветов"
      className="flex flex-wrap gap-x-4 gap-y-1.5 text-xs"
    >
      {items.map((tone) => {
        const styles = CLAIM_TONE_STYLES[tone];
        return (
          <li key={tone} className="flex items-center gap-1.5">
            <span
              className={cn("size-2.5 shrink-0 rounded-full", styles.dot)}
              aria-hidden
            />
            <span className={styles.text}>{styles.label}</span>
            <span className="tabular-nums text-muted-foreground">
              {counts[tone]}
            </span>
          </li>
        );
      })}
    </ul>
  );
}
