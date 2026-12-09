import { ArrowRight, Layers, Lock } from "lucide-react";
import { useId } from "react";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardFooter,
} from "../../../shared/ui";
import type { BoardCardState } from "../model/use-research-board-card-state";

interface ResearchBoardCardProps {
  state: BoardCardState;
  onOpen: () => void;
  onRetry?: () => void;
}

const SUBTITLE: Record<BoardCardState["kind"], string> = {
  pending: "Запускаю приложение",
  loading: "Загружаю сводку",
  analyzing: "Идёт анализ источников",
  failed: "Анализ не удался",
  error: "Не удалось получить сводку",
  ready: "Доска готова",
};

export function ResearchBoardCard({
  state,
  onOpen,
  onRetry,
}: ResearchBoardCardProps) {
  const titleId = useId();
  const frozen = state.kind === "ready" && state.frozen;
  const busy =
    state.kind === "pending" ||
    state.kind === "loading" ||
    state.kind === "analyzing";

  return (
    <Card
      role="group"
      aria-labelledby={titleId}
      aria-busy={busy}
      className="relative w-full max-w-sm gap-3 py-4"
    >
      <CardContent className="grid gap-3 px-4">
        <p role="status" className="sr-only">
          {SUBTITLE[state.kind]}
        </p>
        <div className="flex items-center gap-3">
          <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-muted">
            <Layers className="size-5" aria-hidden />
          </span>
          <div className="min-w-0 flex-1">
            <h3 id={titleId} className="truncate text-sm font-medium">
              Research Board
            </h3>
            <p aria-hidden className="truncate text-xs text-muted-foreground">
              {SUBTITLE[state.kind]}
            </p>
          </div>
          {frozen && (
            <Badge variant="outline" className="shrink-0 gap-1">
              <Lock className="size-3" aria-hidden />
              Только чтение
            </Badge>
          )}
        </div>
      </CardContent>

      <CardFooter className="justify-end px-4">
        {state.kind === "error" ? (
          <Button size="sm" variant="outline" onClick={onRetry}>
            Повторить
          </Button>
        ) : (
          <Button
            size="sm"
            onClick={onOpen}
            disabled={busy || state.kind === "failed"}
          >
            {frozen ? "Посмотреть" : "Открыть доску"}
            <ArrowRight className="size-4" aria-hidden />
          </Button>
        )}
      </CardFooter>
    </Card>
  );
}
