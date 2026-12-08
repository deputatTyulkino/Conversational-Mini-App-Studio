import {
  Check,
  CircleAlert,
  CircleCheck,
  CircleDashed,
  CircleX,
  X,
} from "lucide-react";
import { useId } from "react";
import {
  getLinkTone,
  LINK_TONE_STYLES,
  type LinkTone,
} from "../../../entities/research-board/lib/link-tone";
import type {
  Evidence,
  EvidenceStatus,
  Fragment,
} from "../../../entities/research-board/model/types";

import type { ReviewStatus } from "../../../features/review-research-board/model/use-board-action";
import { cn } from "../../../shared/lib/cn";
import { Badge, Button } from "../../../shared/ui";

interface EvidenceCardProps {
  evidence: Evidence;
  fragment: Fragment | undefined;
  sourceName: string | undefined;
  readOnly: boolean;
  onReview: (status: ReviewStatus) => void;
}

const TONE_ICON: Record<LinkTone, typeof CircleCheck> = {
  neutral: CircleDashed,
  confirmed: CircleCheck,
  contradiction: CircleAlert,
  rejected: CircleX,
};

const STATUS_LABEL: Record<EvidenceStatus, string> = {
  proposed: "Не проверена",
  accepted: "Принята",
  rejected: "Отклонена",
};

export function EvidenceCard({
  evidence,
  fragment,
  sourceName,
  readOnly,
  onReview,
}: EvidenceCardProps) {
  const baseId = useId();
  const titleId = `${baseId}-title`;
  const textId = `${baseId}-text`;
  const tone = getLinkTone(evidence);
  const styles = LINK_TONE_STYLES[tone];
  const Icon = TONE_ICON[tone];
  const relationLabel =
    evidence.relation === "supports" ? "Подтверждает" : "Противоречит";
  const describedBy = fragment ? textId : undefined;

  return (
    <div
      role="group"
      aria-labelledby={titleId}
      className={cn(
        "min-w-0 flex-1 rounded-lg border-2 bg-card p-3",
        styles.border,
      )}
    >
      <div className="mb-2 flex items-center gap-2">
        <Icon className={cn("size-4 shrink-0", styles.text)} aria-hidden />
        <span id={titleId} className={cn("text-sm font-medium", styles.text)}>
          {relationLabel}
        </span>
        <Badge variant="outline" className="ml-auto shrink-0">
          {STATUS_LABEL[evidence.status]}
        </Badge>
      </div>

      {fragment ? (
        <>
          <p id={textId} className="line-clamp-4 text-sm">
            {fragment.text}
          </p>
          {sourceName && (
            <p className="mt-1 truncate text-xs text-muted-foreground">
              {sourceName}
              {fragment.page ? `, стр. ${fragment.page}` : ""}
            </p>
          )}
        </>
      ) : (
        <p className="text-sm text-muted-foreground">Фрагмент недоступен</p>
      )}

      {!readOnly && (
        <div className="mt-3 flex flex-wrap gap-2">
          <Button
            size="sm"
            className="h-10 lg:h-8"
            variant={evidence.status === "accepted" ? "default" : "outline"}
            aria-pressed={evidence.status === "accepted"}
            aria-describedby={describedBy}
            onClick={() => onReview("accepted")}
          >
            <Check className="size-4" aria-hidden />
            Принять
          </Button>
          <Button
            size="sm"
            className="h-10 lg:h-8"
            variant={evidence.status === "rejected" ? "destructive" : "outline"}
            aria-pressed={evidence.status === "rejected"}
            aria-describedby={describedBy}
            onClick={() => onReview("rejected")}
          >
            <X className="size-4" aria-hidden />
            Отклонить
          </Button>
        </div>
      )}
    </div>
  );
}
