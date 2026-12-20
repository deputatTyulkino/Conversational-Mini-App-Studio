import {
  useMutation,
  useQueryClient,
  useIsMutating,
} from "@tanstack/react-query";
import {
  planQuery,
  previewPlan,
  savePlanChange,
  planResultUrl,
  type PlanChange,
  type PlanRef,
  type Plan,
} from "../../../entities/project-planner";
import {
  upsertMessageInCache,
  useOutboxActions,
  type Message,
} from "../../../entities/message";
import { chatKeys } from "../../../entities/chat";
import { api, unwrap, type ApiResponse } from "../../../shared/api";

export function usePlannerActions(ref: PlanRef) {
  const client = useQueryClient();
  const queryKey = planQuery(ref).queryKey;
  const mutationKey = ["planner-action", ref];
  const busy = useIsMutating({ mutationKey }) > 0;
  const { enqueue, remove } = useOutboxActions();
  const mutation = useMutation({
    mutationKey,
    mutationFn: (change: PlanChange) => savePlanChange(ref, change),
    onMutate: async (change) => {
      await client.cancelQueries({ queryKey });
      const previous = client.getQueryData(queryKey);
      if (previous)
        client.setQueryData(queryKey, previewPlan(previous, change));
      return previous;
    },
    onSuccess: (plan) => {
      client.setQueryData(queryKey, plan);
    },
    onError: (_error, _change, previous) => {
      if (previous) client.setQueryData(queryKey, previous);
    },
    onSettled: () => client.invalidateQueries({ queryKey }),
  });
  const result = useMutation<Message, Error, Plan, string>({
    mutationKey,
    mutationFn: () =>
      api.post<ApiResponse<Message>>(planResultUrl(ref)).then(unwrap),
    onMutate: (plan) => {
      const id = crypto.randomUUID();
      enqueue(ref.chatId, {
        id,
        chat_id: ref.chatId,
        created_at: new Date().toISOString(),
        role: "assistant",
        payload: null,
        attachments: [],
        client_state: "sending",
        content: `Итог плана · Конфликтов: ${plan.conflict_count}`,
      });
      return id;
    },
    onSuccess: (message) => {
      upsertMessageInCache(client, ref.chatId, message);
      void client.invalidateQueries({ queryKey: chatKeys.all });
    },
    onSettled: (_data, _err, _vars, id) => {
      if (id) remove(ref.chatId, id);
    },
  });
  const error = mutation.isError
    ? "Не удалось сохранить изменение плана."
    : result.isError
      ? "Не удалось вернуть итог в чат."
      : null;
  return { busy, error, save: mutation.mutate, submit: result.mutate };
}
