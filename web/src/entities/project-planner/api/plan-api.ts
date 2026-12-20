import { queryOptions } from "@tanstack/react-query";
import { api, unwrap, type ApiResponse } from "../../../shared/api";
import type { Plan, PlanRef, PlanChange } from "../model/types";
const path = (r: PlanRef) =>
  `/chats/${r.chatId}/messages/${r.messageId}/project-planner/${r.planId}`;
export const planQuery = (ref: PlanRef) =>
  queryOptions({
    queryKey: ["project-planner", ref],
    queryFn: ({ signal }) =>
      api.get<ApiResponse<Plan>>(path(ref), { signal }).then(unwrap),
    staleTime: 30000,
  });
export function savePlanChange(ref: PlanRef, change: PlanChange) {
  const url = path(ref);
  if (change.kind === "dates")
    return api
      .put<ApiResponse<Plan>>(url + "/dates", { interval: change.interval })
      .then(unwrap);
  const { id, ...body } = change.task;
  return (
    change.kind === "add"
      ? api.post<ApiResponse<Plan>>(url + "/tasks", body)
      : api.put<ApiResponse<Plan>>(url + "/tasks/" + id, body)
  ).then(unwrap);
}
export const planResultUrl = (ref: PlanRef) => path(ref) + "/result";
