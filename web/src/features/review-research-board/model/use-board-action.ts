import { useMemo } from "react";
import { toast } from "sonner";
import { useResearchBoardStore } from "../../../entities/research-board/model/board-store";
import type {
  BoardRef,
  EvidenceStatus,
  Uuid,
} from "../../../entities/research-board/model/types";

export type ReviewStatus = Exclude<EvidenceStatus, "proposed">;

export function useBoardActions(ref: BoardRef) {
  const deleteClaim = useResearchBoardStore((state) => state.deleteClaim);
  const reviewEvidence = useResearchBoardStore((state) => state.reviewEvidence);

  return useMemo(
    () => ({
      deleteClaim: (claimId: Uuid) =>
        deleteClaim(ref, claimId).catch(() => {
          toast.error("Не удалось удалить утверждение");
        }),
      reviewEvidence: (evidenceId: Uuid, status: ReviewStatus) =>
        reviewEvidence(ref, evidenceId, status).catch(() => {
          toast.error("Не удалось сохранить решение");
        }),
    }),
    [ref, deleteClaim, reviewEvidence],
  );
}
