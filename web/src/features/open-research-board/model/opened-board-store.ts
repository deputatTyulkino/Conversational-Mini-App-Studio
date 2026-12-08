import { create } from "zustand";
import type { BoardRef } from "../../../entities/research-board/model/types";

interface OpenedBoardStore {
  ref: BoardRef | null;
  isOpen: boolean;
  open: (ref: BoardRef) => void;
  close: () => void;
}

export const useOpenedBoardStore = create<OpenedBoardStore>((set) => ({
  ref: null,
  isOpen: false,
  open: (ref) => set({ ref, isOpen: true }),
  close: () => set({ isOpen: false }),
}));
