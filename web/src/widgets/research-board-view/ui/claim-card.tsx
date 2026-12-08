import { Trash2 } from "lucide-react";
import {
  CLAIM_TONE_STYLES,
  type ClaimTone,
} from "../../../entities/research-board/lib/claim-tone";
import type { Claim } from "../../../entities/research-board/model/types";
import { cn } from "../../../shared/lib/cn";
import { Badge, Button } from "../../../shared/ui";

interface ClaimCardProps {
  claim: Claim;
  tone: ClaimTone;
  readOnly: boolean;
  onDelete: () => void;
}

const shorten = (text: string, limit: number) =>
  text.length > limit ? `${text.slice(0, limit)}…` : text;

export function ClaimCard({ claim, tone, readOnly, onDelete }: ClaimCardProps) {
  const styles = CLAIM_TONE_STYLES[tone];

  return (
    <div
      className={cn(
        "min-w-0 rounded-lg border border-l-4 bg-card p-3",
        styles.accent,
      )}
    >
      <div className="flex items-start gap-2">
        <p
          id={`claim-text-${claim.id}`}
          className="min-w-0 flex-1 text-sm font-medium"
        >
          {claim.text}
        </p>
        {!readOnly && (
          <Button
            size="icon"
            variant="ghost"
            className="size-10 shrink-0 lg:size-8"
            aria-label={`Удалить утверждение: ${shorten(claim.text, 60)}`}
            onClick={onDelete}
          >
            <Trash2 className="size-4" aria-hidden />
          </Button>
        )}
      </div>
      <Badge variant="outline" className={cn("mt-2", styles.text)}>
        {styles.label}
      </Badge>
    </div>
  );
}
