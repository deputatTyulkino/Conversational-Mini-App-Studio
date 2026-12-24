import { api, unwrap, type ApiResponse } from "../../../shared/api";
import type {
  DatasetRead,
  DatasetScenario,
  DatasetRef,
  DatasetViewRequest,
} from "../model/types";

const datasetUrl = ({ chatId, messageId, datasetId }: DatasetRef) =>
  `/chats/${chatId}/messages/${messageId}/data-explorer/${datasetId}`;

export const dataExplorerApi = {
  submitResult: (ref: DatasetRef, scenario: DatasetScenario) =>
    api
      .post<
        ApiResponse<
          Pick<
            import("../../message").SendMessageResult,
            "user_message" | "assistant_message"
          >
        >
      >(`${datasetUrl(ref)}/result`, scenario)
      .then(unwrap),
  getDataset: (ref: DatasetRef, signal?: AbortSignal) =>
    api.get<ApiResponse<DatasetRead>>(datasetUrl(ref), { signal }).then(unwrap),

  getView: (
    ref: DatasetRef,
    settings: DatasetViewRequest,
    signal?: AbortSignal,
  ) =>
    api
      .post<ApiResponse<DatasetRead>>(`${datasetUrl(ref)}/view`, settings, {
        signal,
      })
      .then(unwrap),
};
