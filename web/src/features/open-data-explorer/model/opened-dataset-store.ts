import { create } from "zustand";
import type { DatasetRef } from "../../../entities/data-explorer";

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
