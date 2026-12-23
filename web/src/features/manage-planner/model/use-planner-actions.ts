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
  type Exchange = { user_message: Message; assistant_message: Message };
  const result = useMutation<Exchange, Error, Plan, string>({
    mutationKey,
    mutationFn: () =>
      api.post<ApiResponse<Exchange>>(planResultUrl(ref)).then(unwrap),
    onMutate: () => {
      const id = crypto.randomUUID();
      enqueue(ref.chatId, {
        id,
        chat_id: ref.chatId,
        created_at: new Date().toISOString(),
        role: "user",
        payload: null,
        attachments: [],
        client_state: "sending",
        content: "Вернуть в чат",
      });
      return id;
    },
    onSuccess: (exchange, plan) => {
      upsertMessageInCache(client, ref.chatId, exchange.user_message);
      upsertMessageInCache(client, ref.chatId, exchange.assistant_message);
      client.setQueryData(queryKey, { ...plan, is_frozen: true });
      void client.invalidateQueries({ queryKey: chatKeys.all });
    },
    onSettled: (_data, _err, _vars, id) => {
      if (id) remove(ref.chatId, id);
      void client.invalidateQueries({ queryKey });
    },
  });
  const error = mutation.isError
    ? "Не удалось сохранить изменение плана."
    : result.isError
      ? "Не удалось вернуть итог в чат."
      : null;
  return { busy, error, save: mutation.mutate, submit: result.mutate };
}
