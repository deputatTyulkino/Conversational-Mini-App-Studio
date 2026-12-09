import { useQuery } from "@tanstack/react-query";
import { researchBoardApi } from "../api/research-board-api";
import { isNotFound } from "../lib/is-not-found";
import type { BoardRef } from "./types";

const POLL_INTERVAL_MS = 1500;
const MAX_POLLS = 400;
const SUMMARY_STALE_MS = 30_000;

export const boardSummaryRootKey = ["research-board", "summary"] as const;

export const boardSummaryKey = (ref: BoardRef) =>
  [...boardSummaryRootKey, ref.chatId, ref.messageId, ref.boardId] as const;

export function useBoardSummary(ref: BoardRef | null) {
  return useQuery({
    queryKey: ref ? boardSummaryKey(ref) : [...boardSummaryRootKey, "disabled"],
    queryFn: () => researchBoardApi.getSummary(ref as BoardRef),
    enabled: ref !== null,
    staleTime: SUMMARY_STALE_MS,
    retry: (failureCount, error) => failureCount < 2 && !isNotFound(error),
    refetchInterval: (query) =>
      query.state.data?.status === "analyzing" &&
      query.state.dataUpdateCount < MAX_POLLS
        ? POLL_INTERVAL_MS
        : false,
  });
}
