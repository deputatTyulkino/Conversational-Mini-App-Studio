import type { BoardHostMessage, BoardRef } from "../model/types";

export const RESEARCH_BOARD_APP_ID = "research_board";

type RouteLike = {
  type?: string;
  decision?: { status?: string; app_id?: string | null };
};

export const isResearchBoardRoute = (payload: unknown): boolean => {
  const route = payload as RouteLike | null | undefined;
  return (
    route?.type === "route" &&
    route.decision?.status === "matched" &&
    route.decision.app_id === RESEARCH_BOARD_APP_ID
  );
};

export const boardRefFromMessage = (
  message: BoardHostMessage,
): BoardRef | null => {
  if (!isResearchBoardRoute(message.payload)) return null;
  const inspect = message.inspect_payload;
  if (!inspect || inspect.app_id !== RESEARCH_BOARD_APP_ID) return null;
  return {
    chatId: message.chat_id,
    messageId: message.id,
    boardId: inspect.instance_id,
  };
};

export const hasResearchBoard = (message: BoardHostMessage): boolean =>
  boardRefFromMessage(message) !== null ||
  isResearchBoardRoute(message.payload);
