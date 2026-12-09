import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type ReactNode } from "react";
import { researchBoardApi } from "../../../entities/research-board/api/research-board-api";
import { useResearchBoardStore } from "../../../entities/research-board/model/board-store";
import type { BoardRef } from "../../../entities/research-board/model/types";
import {
  boardSummaryKey,
  useBoardSummary,
} from "../../../entities/research-board/model/use-board-summary";
import { useOpenedBoardStore } from "../../../features/open-research-board/model/opened-board-store";
import {
  Alert,
  AlertDescription,
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  Skeleton,
} from "../../../shared/ui";

interface ResearchBoardPanelProps {
  renderBoard?: (ref: BoardRef) => ReactNode;
}

function PanelSkeleton() {
  return (
    <div className="grid gap-3 p-4" aria-hidden>
      <Skeleton className="h-6 w-2/3" />
      <Skeleton className="h-24 w-full" />
      <Skeleton className="h-24 w-full" />
    </div>
  );
}

function PanelBody({
  target,
  renderBoard,
}: {
  target: BoardRef;
  renderBoard?: (ref: BoardRef) => ReactNode;
}) {
  const summary = useBoardSummary(target);
  const status = summary.data?.status;
  const entry = useResearchBoardStore((state) => state.boards[target.boardId]);

  const board = useQuery({
    queryKey: ["research-board", "board", target.boardId],
    queryFn: async () => {
      const data = await researchBoardApi.getBoard(target);
      useResearchBoardStore.getState().hydrate(data);
      return data;
    },
    enabled: status === "ready",
    gcTime: 0,
    staleTime: Infinity,
    refetchOnWindowFocus: false,
  });

  const failed = summary.isError || board.isError;
  const ready = status === "ready" && board.isSuccess && entry !== undefined;
  const loading = !failed && status !== "failed" && !ready;

  const announcement = (() => {
    if (failed) return "Не удалось загрузить доску";
    if (status === "failed") return "Анализ источников завершился ошибкой";
    if (ready) return "Доска загружена";
    return "Анализирую источники";
  })();

  const renderContent = () => {
    if (failed) {
      return (
        <div className="p-4">
          <Alert variant="destructive">
            <AlertDescription>
              Не удалось загрузить доску. Закройте панель и откройте её снова.
            </AlertDescription>
          </Alert>
        </div>
      );
    }
    if (status === "failed") {
      return (
        <div className="p-4">
          <Alert variant="destructive">
            <AlertDescription>
              Анализ источников завершился ошибкой.
            </AlertDescription>
          </Alert>
        </div>
      );
    }
    if (!ready) return <PanelSkeleton />;
    if (renderBoard) return renderBoard(target);
    return (
      <p className="p-4 text-sm text-muted-foreground">
        Утверждений на доске: {Object.keys(entry.claims).length}
      </p>
    );
  };

  return (
    <>
      <p role="status" className="sr-only">
        {announcement}
      </p>
      <div className="min-h-0 flex-1 overflow-y-auto" aria-busy={loading}>
        {renderContent()}
      </div>
    </>
  );
}

export function ResearchBoardPanel({ renderBoard }: ResearchBoardPanelProps) {
  const queryClient = useQueryClient();
  const target = useOpenedBoardStore((state) => state.ref);
  const isOpen = useOpenedBoardStore((state) => state.isOpen);
  const close = useOpenedBoardStore((state) => state.close);

  const handleOpenChange = (open: boolean) => {
    if (open || !target) return;
    close();
    void queryClient.invalidateQueries({ queryKey: boardSummaryKey(target) });
  };

  return (
    <Sheet open={isOpen} onOpenChange={handleOpenChange}>
      <SheetContent
        side="right"
        className="gap-0 p-0 data-[side=right]:w-full data-[side=right]:sm:w-1/2 data-[side=right]:sm:max-w-none"
      >
        <SheetHeader className="border-b p-4">
          <SheetTitle>Research Board</SheetTitle>
          <SheetDescription className="sr-only">
            Проверка утверждений и связей между источниками
          </SheetDescription>
        </SheetHeader>
        {target && (
          <PanelBody
            key={target.boardId}
            target={target}
            renderBoard={renderBoard}
          />
        )}
      </SheetContent>
    </Sheet>
  );
}
