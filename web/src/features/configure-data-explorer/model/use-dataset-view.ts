import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import {
  dataExplorerApi,
  useDataExplorer,
  type DatasetRead,
  type DatasetRef,
  type DatasetViewRequest,
} from "../../../entities/data-explorer";
import { getErrorMessage } from "../../../shared/api";
import { previewView } from "./preview-view";

interface Selection {
  settings: DatasetViewRequest;
  data: DatasetRead;
}

interface ViewState {
  key: string;
  confirmed?: Selection;
  pending?: Selection;
  error?: string;
}

export function useDatasetView(ref: DatasetRef) {
  const base = useDataExplorer(ref);
  const key = JSON.stringify([ref.chatId, ref.messageId, ref.datasetId]);
  const [state, setState] = useState<ViewState>({ key });
  if (state.key !== key) setState({ key });

  const mutation = useMutation({
    mutationFn: async (settings: DatasetViewRequest) => {
      const data = await dataExplorerApi.getView(ref, settings);
      if (data.status !== "completed" || !data.view)
        throw new Error("Dataset unavailable");
      return data;
    },
  });
  function apply(settings: DatasetViewRequest) {
    if (!base.data?.view) return;
    const pending = { settings, data: previewView(base.data, settings) };
    setState((current) => ({ ...current, pending, error: undefined }));
    mutation.mutate(settings, {
      onSuccess(data) {
        setState((current) =>
          current.pending === pending
            ? { key, confirmed: { settings, data } }
            : current,
        );
      },
      onError(error) {
        setState((current) =>
          current.pending === pending
            ? {
                key,
                confirmed: current.confirmed,
                error: getErrorMessage(
                  error,
                  "Не удалось применить настройки таблицы.",
                ),
              }
            : current,
        );
      },
    });
  }
  const initial = ref.scenario;
  const initialSettings = {
    filters: initial?.filters ?? [],
    chart: initial?.chart ?? null,
  };
  const selection =
    state.pending ??
    state.confirmed ??
    (initial && base.data?.view
      ? {
          settings: initialSettings,
          data: previewView(base.data, initialSettings),
        }
      : undefined);
  return {
    data: selection?.data ?? base.data,
    source: base.data,
    settings: selection?.settings ?? {},
    isPending: !!state.pending,
    error: state.error ?? (base.isError ? getErrorMessage(base.error) : null),
    apply,
  };
}
