import { skipToken, useQuery } from "@tanstack/react-query";
import { ApiError, isRequestCanceled } from "../../../shared/api";
import { dataExplorerApi } from "../api/data-explorer-api";
import type { DatasetRef, DatasetViewRequest } from "./types";

export function useDataExplorer(
  ref: DatasetRef | null,
  settings?: DatasetViewRequest,
) {
  return useQuery({
    queryKey: ["data-explorer", ref, settings ?? null],
    queryFn: ref
      ? ({ signal }) =>
          settings
            ? dataExplorerApi.getView(ref, settings, signal)
            : dataExplorerApi.getDataset(ref, signal)
      : skipToken,
    staleTime: 30_000,
    retry: (count, error) =>
      count < 2 &&
      !isRequestCanceled(error) &&
      !(
        error instanceof ApiError &&
        error.status !== null &&
        error.status >= 400 &&
        error.status < 500
      ),
    refetchInterval: ({ state }) =>
      state.status === "success" && state.data?.status === "started"
        ? 1500
        : false,
  });
}
