import { create } from "zustand";
import type { PlanRef } from "./types";

interface OpenedPlanStore {
  ref: PlanRef | null;
  open: (ref: PlanRef) => void;
  close: () => void;
}

export const useOpenedPlanStore = create<OpenedPlanStore>((set) => ({
  ref: null,
  open: (ref) => set({ ref }),
  close: () => set({ ref: null }),
}));

type PlanMessage = {
  role: string;
  id: string;
  chat_id: string;
  payload: { decision: { status: string; app_id: string | null } } | null;
  inspect_payload?: { app_id: string; instance_id: string } | null;
};

export function planRefFromMessage(message: PlanMessage): PlanRef | null {
  const decision = message.payload?.decision;
  const inspect = message.inspect_payload;
  if (
    message.role !== "assistant" ||
    decision?.status !== "matched" ||
    decision.app_id !== "project_planner" ||
    inspect?.app_id !== "project_planner"
  )
    return null;
  return {
    chatId: message.chat_id,
    messageId: message.id,
    planId: inspect.instance_id,
  };
}

export function openPlanFromMessage(message: PlanMessage) {
  const ref = planRefFromMessage(message);
  if (ref) useOpenedPlanStore.getState().open(ref);
}
