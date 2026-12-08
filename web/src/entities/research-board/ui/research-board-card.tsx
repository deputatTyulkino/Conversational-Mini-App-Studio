import {
  ArrowRight,
  CircleAlert,
  CircleCheck,
  CircleHelp,
  Layers,
  Lock,
} from "lucide-react";
import { useId, type ReactNode } from "react";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardFooter,
  Skeleton,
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

function Stat({
  icon,
  label,
  value,
}: {
  icon: ReactNode;
  label: string;
  value: number;
}) {
  return (
    <div className="flex items-center gap-2 text-sm">
      {icon}
      <span className="text-muted-foreground">{label}</span>
      <span className="ml-auto font-medium tabular-nums">{value}</span>
    </div>
  );
}

function CardBody({ state }: { state: BoardCardState }) {
  if (
    state.kind === "pending" ||
    state.kind === "loading" ||
    state.kind === "analyzing"
  ) {
    return (
      <div className="grid gap-2" aria-hidden>
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-4/5" />
        <Skeleton className="h-4 w-3/5" />
      </div>
    );
  }

  if (state.kind === "failed" || state.kind === "error") {
    return (
      <div className="flex items-center gap-2 text-sm text-red-700 dark:text-red-400">
        <CircleAlert className="size-4 shrink-0" aria-hidden />
        <span>
          {state.kind === "failed"
            ? "Не удалось разобрать источники."
            : "Сводка недоступна."}
        </span>
      </div>
    );
  }

  const { summary } = state;

  return (
    <div className="grid gap-1.5">
      <Stat
        icon={<Layers className="size-4 text-muted-foreground" aria-hidden />}
        label="Утверждений"
        value={summary.claims_total}
      />
      <Stat
        icon={
          <CircleCheck
            className="size-4 text-green-600 dark:text-green-500"
            aria-hidden
          />
        }
        label="Подтверждено"
        value={summary.claims_supported}
      />
      <Stat
        icon={<CircleAlert className="size-4 text-amber-500" aria-hidden />}
        label="С противоречием"
        value={summary.claims_contradicted + summary.claims_mixed}
      />
      <Stat
        icon={
          <CircleHelp className="size-4 text-muted-foreground" aria-hidden />
        }
        label="Без источника"
        value={summary.claims_unsupported}
      />
    </div>
  );
}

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
      className="w-full max-w-sm gap-3 py-4"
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
        <CardBody state={state} />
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
