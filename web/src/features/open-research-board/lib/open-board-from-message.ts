import type { QueryClient } from "@tanstack/react-query";
import type { Message } from "../../../entities/message";
import {
  boardRefFromMessage,
  boardSummaryRootKey,
} from "../../../entities/research-board";
import { useOpenedBoardStore } from "../model/opened-board-store";

export function openBoardFromMessage(
  queryClient: QueryClient,
  message: Message,
) {
  const ref = boardRefFromMessage(message);
  if (!ref) return;
  void queryClient.invalidateQueries({ queryKey: boardSummaryRootKey });
  useOpenedBoardStore.getState().open(ref);
}
