import { api, unwrap, type ApiResponse } from "../../../shared/api";
import type {
  AddClaimResult,
  BoardRead,
  BoardRef,
  BoardSummaryRead,
  Evidence,
  EvidenceStatus,
  SubmitResultBody,
  SubmitResultResponse,
  Uuid,
} from "../model/types";

const boardUrl = (ref: BoardRef) =>
  `/chats/${ref.chatId}/messages/${ref.messageId}/research-boards/${ref.boardId}`;

export const researchBoardApi = {
  getBoard: (ref: BoardRef) =>
    api.get<ApiResponse<BoardRead>>(boardUrl(ref)).then(unwrap),

  getSummary: (ref: BoardRef) =>
    api
      .get<ApiResponse<BoardSummaryRead>>(`${boardUrl(ref)}/summary`)
      .then(unwrap),

  deleteClaim: (
    ref: BoardRef,
    claimId: Uuid,
    body: { expected_revision: number; confirmed: boolean },
  ) =>
    api
      .delete<ApiResponse<{ board_id: Uuid; revision: number }>>(
        `${boardUrl(ref)}/claims/${claimId}`,
        { data: body },
      )
      .then(unwrap),

  reviewEvidence: (
    ref: BoardRef,
    evidenceId: Uuid,
    body: {
      expected_revision: number;
      status: Exclude<EvidenceStatus, "proposed">;
    },
  ) =>
    api
      .patch<ApiResponse<{ revision: number; evidence: Evidence }>>(
        `${boardUrl(ref)}/evidence/${evidenceId}`,
        body,
      )
      .then(unwrap),

  addClaim: (
    ref: BoardRef,
    body: {
      expected_revision: number;
      text: string;
      fragment_id: Uuid;
      start: number;
      end: number;
    },
  ) =>
    api
      .post<ApiResponse<AddClaimResult>>(`${boardUrl(ref)}/claims`, body)
      .then(unwrap),

  submitResult: (ref: BoardRef, body: SubmitResultBody) =>
    api
      .post<ApiResponse<SubmitResultResponse>>(`${boardUrl(ref)}/submit`, body)
      .then(unwrap),
};
