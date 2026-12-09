import { boardRefFromMessage, isResearchBoardRoute } from "../lib/board-ref";
import { isNotFound } from "../lib/is-not-found";
import type {
  BoardHostMessage,
  BoardRef,
  BoardSummary,
  BoardSummaryRead,
} from "./types";
import { useBoardSummary } from "./use-board-summary";

export type BoardCardState =
  | { kind: "pending" }
  | { kind: "loading" }
  | { kind: "analyzing" }
  | { kind: "failed" }
  | { kind: "error" }
  | { kind: "ready"; summary: BoardSummary; frozen: boolean };

interface ResolveArgs {
  routed: boolean;
  ref: BoardRef | null;
  data: BoardSummaryRead | undefined;
  isError: boolean;
}

export function resolveCardState({
  routed,
  ref,
  data,
  isError,
}: ResolveArgs): BoardCardState | null {
  if (!ref) return routed ? { kind: "pending" } : null;
  if (data) {
    if (data.status === "analyzing") return { kind: "analyzing" };
    if (data.status === "failed") return { kind: "failed" };
    return { kind: "ready", summary: data.summary, frozen: data.is_frozen };
  }
  return isError ? { kind: "error" } : { kind: "loading" };
}

export function useResearchBoardCardState(message: BoardHostMessage) {
  const ref = boardRefFromMessage(message);
  const query = useBoardSummary(ref);
  const routed = isResearchBoardRoute(message.payload);
  const state = isNotFound(query.error)
    ? null
    : resolveCardState({
        routed,
        ref,
        data: query.data,
        isError: query.isError,
      });
  return { state, ref, retry: query.refetch };
}
