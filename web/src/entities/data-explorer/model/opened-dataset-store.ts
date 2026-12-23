import { create } from "zustand";
import type { DatasetRef } from "./types";

interface OpenedDatasetStore {
  ref: DatasetRef | null;
  open: (ref: DatasetRef) => void;
  close: () => void;
}

export const useOpenedDatasetStore = create<OpenedDatasetStore>((set) => ({
  ref: null,
  open: (ref) => set({ ref }),
  close: () => set({ ref: null }),
}));

type DatasetMessage = {
  role: string;
  id: string;
  chat_id: string;
  payload: { decision: { status: string; app_id: string | null } } | null;
  inspect_payload?: { app_id: string; instance_id: string } | null;
};

export function datasetRefFromMessage(
  message: DatasetMessage,
): DatasetRef | null {
  const decision = message.payload?.decision;
  const inspect = message.inspect_payload;
  if (
    message.role !== "assistant" ||
    decision?.status !== "matched" ||
    decision.app_id !== "data_explorer" ||
    inspect?.app_id !== "data_explorer"
  )
    return null;
  return {
    chatId: message.chat_id,
    messageId: message.id,
    datasetId: inspect.instance_id,
  };
}

export function openDatasetFromMessage(message: DatasetMessage) {
  const ref = datasetRefFromMessage(message);
  if (ref) useOpenedDatasetStore.getState().open(ref);
}
