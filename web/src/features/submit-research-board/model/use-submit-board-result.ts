import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { chatKeys } from "../../../entities/chat";
import {
  upsertMessageInCache,
  useOutboxActions,
} from "../../../entities/message";
import { researchBoardApi } from "../../../entities/research-board/api/research-board-api";
import {
  enqueueBoardTask,
  useResearchBoardStore,
} from "../../../entities/research-board/model/board-store";
import type { BoardRef } from "../../../entities/research-board/model/types";
import { boardSummaryKey } from "../../../entities/research-board/model/use-board-summary";

export const RETURN_TO_CHAT_TEXT = "Вернуть в чат";

type SubmitVars = {
  userClientId: string;
  assistantClientId: string;
};

type Options = {
  onSuccess?: () => void;
};

export function useSubmitBoardResult(ref: BoardRef, options: Options = {}) {
  const queryClient = useQueryClient();
  const { enqueue, remove } = useOutboxActions();

  const mutation = useMutation({
    mutationFn: (vars: SubmitVars) =>
      enqueueBoardTask(ref, () =>
        researchBoardApi.submitResult(ref, {
          expected_revision:
            useResearchBoardStore.getState().boards[ref.boardId]?.meta
              .revision ?? 0,
          user_client_message_id: vars.userClientId,
          assistant_client_message_id: vars.assistantClientId,
        }),
      ),

    onMutate: (vars) => {
      enqueue(ref.chatId, {
        id: vars.userClientId,
        chat_id: ref.chatId,
        role: "user",
        content: RETURN_TO_CHAT_TEXT,
        payload: null,
        created_at: new Date().toISOString(),
        attachments: [],
        client_state: "sending",
      });
    },

    onSuccess: (data, vars) => {
      upsertMessageInCache(queryClient, ref.chatId, data.user_message);
      upsertMessageInCache(queryClient, ref.chatId, data.assistant_message);
      remove(ref.chatId, vars.userClientId);
      useResearchBoardStore.getState().hydrate(data.board);
      void queryClient.invalidateQueries({ queryKey: boardSummaryKey(ref) });
      void queryClient.invalidateQueries({ queryKey: chatKeys.all });
      options.onSuccess?.();
    },

    onError: (_error, vars) => {
      remove(ref.chatId, vars.userClientId);
      useResearchBoardStore.getState().setFrozen(ref.boardId, false);
      toast.error("Не удалось вернуть результат в чат");
    },
  });

  const submit = () => {
    const store = useResearchBoardStore.getState();
    const entry = store.boards[ref.boardId];
    if (!entry || entry.meta.is_frozen) return;
    store.setFrozen(ref.boardId, true);
    mutation.mutate({
      userClientId: crypto.randomUUID(),
      assistantClientId: crypto.randomUUID(),
    });
  };

  return { submit, isPending: mutation.isPending };
}
