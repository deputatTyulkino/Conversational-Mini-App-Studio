import { Lock } from "lucide-react";
import { useMemo, useRef, useState } from "react";
import { countClaimTones } from "../../../entities/research-board/lib/claim-tone";
import { selectClaimsWithEvidence } from "../../../entities/research-board/lib/selectors";
import { useResearchBoardStore } from "../../../entities/research-board/model/board-store";
import type {
  BoardRef,
  Claim,
  Uuid,
} from "../../../entities/research-board/model/types";
import { useOpenedBoardStore } from "../../../features/open-research-board/model/opened-board-store";
import {
  useBoardActions,
  type ReviewStatus,
} from "../../../features/review-research-board/model/use-board-action";
import { useSubmitBoardResult } from "../../../features/submit-research-board/model/use-submit-board-result";
import { SubmitResultBar } from "../../../features/submit-research-board/ui/submit-result-bar";
import { useLiveAnnouncer } from "../../../shared/lib/use-live-announcer";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  Badge,
} from "../../../shared/ui";
import { ClaimLegend } from "./claim-legend";
import { ClaimRow } from "./claim-row";

export function ResearchBoardView({ boardRef }: { boardRef: BoardRef }) {
  const entry = useResearchBoardStore(
    (state) => state.boards[boardRef.boardId],
  );
  const actions = useBoardActions(boardRef);
  const close = useOpenedBoardStore((state) => state.close);
  const submit = useSubmitBoardResult(boardRef, { onSuccess: close });
  const { message, announce } = useLiveAnnouncer();
  const [claimToDelete, setClaimToDelete] = useState<Claim | null>(null);
  const summaryRef = useRef<HTMLDivElement>(null);
  const focusTarget = useRef<{ id: string | null } | null>(null);

  const rows = useMemo(
    () => (entry ? selectClaimsWithEvidence(entry) : []),
    [entry],
  );
  const counts = useMemo(() => countClaimTones(rows), [rows]);

  if (!entry) return null;

  const readOnly = entry.meta.is_frozen;
  const unreviewed = Object.values(entry.evidence).filter(
    (item) => item.status === "proposed",
  ).length;

  const requestDelete = (claim: Claim) => {
    setClaimToDelete(claim);
  };

  const handleReview = (evidenceId: Uuid, status: ReviewStatus) => {
    announce(status === "accepted" ? "Связь принята" : "Связь отклонена");
    void actions.reviewEvidence(evidenceId, status);
  };

  const confirmDelete = () => {
    if (!claimToDelete) return;
    const index = rows.findIndex((row) => row.claim.id === claimToDelete.id);
    const neighbor = rows[index + 1] ?? rows[index - 1];
    focusTarget.current = {
      id: neighbor ? `claim-${neighbor.claim.id}` : null,
    };
    announce("Утверждение удалено");
    setClaimToDelete(null);
    void actions.deleteClaim(claimToDelete.id);
  };

  const resolveFinalFocus = () => {
    const target = focusTarget.current;
    focusTarget.current = null;
    if (!target) return true;
    const element = target.id ? document.getElementById(target.id) : null;
    return element ?? summaryRef.current ?? true;
  };

  return (
    <div className="flex min-h-full flex-col gap-4 p-4">
      <p role="status" className="sr-only">
        {message}
      </p>

      <div
        ref={summaryRef}
        tabIndex={-1}
        className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-muted-foreground outline-none"
      >
        <span>Утверждений: {rows.length}</span>
        <span>Связей на проверке: {unreviewed}</span>
        {readOnly && (
          <Badge variant="outline" className="gap-1">
            <Lock className="size-3" aria-hidden />
            Только чтение
          </Badge>
        )}
      </div>

      <ClaimLegend counts={counts} />

      {rows.length === 0 ? (
        <p className="py-8 text-center text-sm text-muted-foreground">
          Утверждения не найдены
        </p>
      ) : (
        <div className="grid gap-3">
          {rows.map((item) => (
            <ClaimRow
              key={item.claim.id}
              item={item}
              fragments={entry.fragments}
              sources={entry.sources}
              readOnly={readOnly}
              onDeleteClaim={requestDelete}
              onReview={handleReview}
            />
          ))}
        </div>
      )}

      {(!readOnly || submit.isPending) && (
        <SubmitResultBar
          unreviewed={unreviewed}
          pending={submit.isPending}
          onSubmit={submit.submit}
        />
      )}

      <AlertDialog
        open={claimToDelete !== null}
        onOpenChange={(open) => {
          if (!open) setClaimToDelete(null);
        }}
      >
        <AlertDialogContent forceBackdrop finalFocus={resolveFinalFocus}>
          <AlertDialogHeader>
            <AlertDialogTitle>Удалить утверждение?</AlertDialogTitle>
            <AlertDialogDescription>
              Утверждение и все найденные для него связи будут удалены с доски.
              {claimToDelete && (
                <span className="mt-2 line-clamp-3 block text-foreground">
                  {claimToDelete.text}
                </span>
              )}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Отмена</AlertDialogCancel>
            <AlertDialogAction onClick={confirmDelete}>
              Удалить
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
