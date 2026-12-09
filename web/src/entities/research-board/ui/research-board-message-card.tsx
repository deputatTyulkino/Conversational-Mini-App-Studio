import type { Message } from "../../message";
import type { BoardRef } from "../model/types";
import { useResearchBoardCardState } from "../model/use-research-board-card-state";
import { ResearchBoardCard } from "./research-board-card";

interface Props {
  message: Message;
  onOpen: (ref: BoardRef) => void;
}

export function ResearchBoardMessageCard({ message, onOpen }: Props) {
  const { state, ref, retry } = useResearchBoardCardState(message);
  if (!state) return null;

  return (
    <ResearchBoardCard
      state={state}
      onOpen={() => ref && onOpen(ref)}
      onRetry={() => void retry()}
    />
  );
}
