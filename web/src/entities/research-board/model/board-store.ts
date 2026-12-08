import { create } from "zustand";
import { researchBoardApi } from "../api/research-board-api";
import type {
  AddClaimResult,
  BoardMeta,
  BoardRead,
  BoardRef,
  Claim,
  Evidence,
  EvidenceStatus,
  Fragment,
  Source,
  Uuid,
} from "./types";

interface BoardEntry {
  meta: BoardMeta;
  sources: Record<Uuid, Source>;
  fragments: Record<Uuid, Fragment>;
  claims: Record<Uuid, Claim>;
  evidence: Record<Uuid, Evidence>;
}

interface ResearchBoardStore {
  boards: Record<Uuid, BoardEntry>;
  hydrate: (board: BoardRead) => void;
  reload: (ref: BoardRef) => Promise<void>;
  setFrozen: (boardId: Uuid, frozen: boolean) => void;
  deleteClaim: (ref: BoardRef, claimId: Uuid) => Promise<void>;
  reviewEvidence: (
    ref: BoardRef,
    evidenceId: Uuid,
    status: Exclude<EvidenceStatus, "proposed">,
  ) => Promise<void>;
  applyAddedClaim: (boardId: Uuid, result: AddClaimResult) => void;
}

const indexById = <T extends { id: Uuid }>(items: T[]): Record<Uuid, T> =>
  Object.fromEntries(items.map((item) => [item.id, item]));

const toEntry = (board: BoardRead): BoardEntry => ({
  meta: board.meta,
  sources: indexById(board.sources),
  fragments: indexById(board.fragments),
  claims: indexById(board.claims),
  evidence: indexById(board.evidence),
});

const queues = new Map<Uuid, Promise<unknown>>();
const inflight = new Map<Uuid, number>();
const dirty = new Map<Uuid, BoardRef>();

export const pendingBoardTasks = (boardId: Uuid) => inflight.get(boardId) ?? 0;

export const enqueueBoardTask = <T>(
  ref: BoardRef,
  task: () => Promise<T>,
): Promise<T> => {
  const { boardId } = ref;
  inflight.set(boardId, pendingBoardTasks(boardId) + 1);
  const previous = queues.get(boardId) ?? Promise.resolve();

  const next = previous
    .catch(() => undefined)
    .then(async () => {
      try {
        return await task();
      } catch (error) {
        dirty.set(boardId, ref);
        throw error;
      } finally {
        const left = pendingBoardTasks(boardId) - 1;
        if (left > 0) {
          inflight.set(boardId, left);
        } else {
          inflight.delete(boardId);
          queues.delete(boardId);
          const target = dirty.get(boardId);
          dirty.delete(boardId);
          if (target) {
            void useResearchBoardStore
              .getState()
              .reload(target)
              .catch(() => undefined);
          }
        }
      }
    });

  queues.set(boardId, next);
  return next;
};

export const useResearchBoardStore = create<ResearchBoardStore>((set, get) => {
  const patch = (boardId: Uuid, update: (entry: BoardEntry) => BoardEntry) =>
    set((state) => {
      const entry = state.boards[boardId];
      return entry
        ? { boards: { ...state.boards, [boardId]: update(entry) } }
        : state;
    });

  const setRevision = (boardId: Uuid, revision: number) =>
    patch(boardId, (entry) => ({
      ...entry,
      meta: { ...entry.meta, revision },
    }));

  const currentRevision = (boardId: Uuid, fallback: number) =>
    get().boards[boardId]?.meta.revision ?? fallback;

  return {
    boards: {},

    hydrate: (board) => {
      const boardId = board.meta.board_id;
      const current = get().boards[boardId];
      if (current) {
        if (pendingBoardTasks(boardId) > 0) return;
        if (board.meta.revision < current.meta.revision) return;
      }
      set((state) => ({
        boards: { ...state.boards, [boardId]: toEntry(board) },
      }));
    },

    reload: async (ref) => {
      const board = await researchBoardApi.getBoard(ref);
      get().hydrate(board);
    },

    setFrozen: (boardId, frozen) =>
      patch(boardId, (entry) => ({
        ...entry,
        meta: { ...entry.meta, is_frozen: frozen },
      })),

    deleteClaim: (ref, claimId) => {
      const entry = get().boards[ref.boardId];
      const claim = entry?.claims[claimId];
      if (!entry || !claim || entry.meta.is_frozen) return Promise.resolve();

      const removedEvidence = Object.values(entry.evidence).filter(
        (item) => item.claim_id === claimId,
      );

      patch(ref.boardId, (current) => ({
        ...current,
        claims: Object.fromEntries(
          Object.entries(current.claims).filter(([id]) => id !== claimId),
        ),
        evidence: Object.fromEntries(
          Object.entries(current.evidence).filter(
            ([, item]) => item.claim_id !== claimId,
          ),
        ),
      }));

      return enqueueBoardTask(ref, async () => {
        try {
          const result = await researchBoardApi.deleteClaim(ref, claimId, {
            expected_revision: currentRevision(
              ref.boardId,
              entry.meta.revision,
            ),
            confirmed: true,
          });
          setRevision(ref.boardId, result.revision);
        } catch (error) {
          patch(ref.boardId, (current) => ({
            ...current,
            claims: { ...current.claims, [claimId]: claim },
            evidence: { ...current.evidence, ...indexById(removedEvidence) },
          }));
          throw error;
        }
      });
    },

    reviewEvidence: (ref, evidenceId, status) => {
      const entry = get().boards[ref.boardId];
      const item = entry?.evidence[evidenceId];
      if (!entry || !item || entry.meta.is_frozen || item.status === status) {
        return Promise.resolve();
      }

      const previous = item.status;

      const setStatus = (value: EvidenceStatus) =>
        patch(ref.boardId, (current) => {
          const target = current.evidence[evidenceId];
          if (!target) return current;
          return {
            ...current,
            evidence: {
              ...current.evidence,
              [evidenceId]: { ...target, status: value },
            },
          };
        });

      setStatus(status);

      return enqueueBoardTask(ref, async () => {
        try {
          const result = await researchBoardApi.reviewEvidence(
            ref,
            evidenceId,
            {
              expected_revision: currentRevision(
                ref.boardId,
                entry.meta.revision,
              ),
              status,
            },
          );
          const alone = pendingBoardTasks(ref.boardId) <= 1;
          patch(ref.boardId, (current) => ({
            ...current,
            meta: { ...current.meta, revision: result.revision },
            evidence:
              alone && current.evidence[evidenceId]
                ? { ...current.evidence, [evidenceId]: result.evidence }
                : current.evidence,
          }));
        } catch (error) {
          setStatus(previous);
          throw error;
        }
      });
    },

    applyAddedClaim: (boardId, result) =>
      patch(boardId, (current) => ({
        ...current,
        meta: { ...current.meta, revision: result.revision },
        claims: { ...current.claims, [result.claim.id]: result.claim },
        evidence: { ...current.evidence, ...indexById(result.evidence) },
        fragments: { ...current.fragments, ...indexById(result.fragments) },
      })),
  };
});
