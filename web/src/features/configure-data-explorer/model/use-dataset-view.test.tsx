// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import type { PropsWithChildren } from "react";
import { afterEach, expect, it, vi } from "vitest";
import {
  dataExplorerApi,
  type DatasetRead,
  type DatasetViewRequest,
} from "../../../entities/data-explorer";
import { useDatasetView } from "./use-dataset-view";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});
const dataset: DatasetRead = {
  status: "completed",
  columns: [
    { name: "region", kind: "text" },
    { name: "sales", kind: "number" },
  ],
  view: {
    rows: [
      ["А", 0],
      ["Б", 3],
      ["А", null],
    ],
    points: [],
  },
  number_bounds: { sales: [0, 3] },
  text_options: { region: ["А", "Б"] },
  error: null,
};

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason: Error) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

it("previews changes immediately, ignores obsolete responses and rolls back a rejected change", async () => {
  const client = new QueryClient();
  vi.spyOn(dataExplorerApi, "getDataset").mockResolvedValue(dataset);
  const old = deferred<DatasetRead>();
  const latest = deferred<DatasetRead>();
  const fail = deferred<DatasetRead>();
  const post = vi
    .spyOn(dataExplorerApi, "getView")
    .mockReturnValueOnce(old.promise)
    .mockReturnValueOnce(latest.promise)
    .mockReturnValueOnce(fail.promise);
  const { result } = renderHook(
    () =>
      useDatasetView({
        chatId: "chat",
        messageId: "message",
        datasetId: "data",
      }),
    {
      wrapper: ({ children }: PropsWithChildren) => (
        <QueryClientProvider client={client}>{children}</QueryClientProvider>
      ),
    },
  );
  await waitFor(() => expect(result.current.data).toEqual(dataset));
  const chart = { x: "region", y: "sales" };
  act(() =>
    result.current.apply({
      filters: [{ column: "region", values: ["А"] }],
      chart,
    }),
  );
  expect(result.current.data?.view).toEqual({
    rows: [
      ["А", 0],
      ["А", null],
    ],
    points: [["А", 0]],
  });
  const settings: DatasetViewRequest = {
    filters: [{ column: "sales", minimum: 2, maximum: 3 }],
    chart,
  };
  act(() => result.current.apply(settings));
  expect(result.current.data?.view?.rows).toEqual([["Б", 3]]);
  await waitFor(() => expect(post).toHaveBeenCalledTimes(2));
  const confirmed = { ...dataset, view: result.current.data!.view };
  await act(async () => latest.resolve(confirmed));
  await waitFor(() => expect(result.current.isPending).toBe(false));
  await act(async () => old.resolve(dataset));
  expect(result.current.settings).toEqual(settings);
  act(() => result.current.apply({}));
  expect(result.current.data?.view).toEqual(dataset.view);
  await waitFor(() => expect(post).toHaveBeenCalledTimes(3));
  await act(async () => fail.reject(new Error("offline")));
  await waitFor(() => expect(result.current.error).toBeTruthy());
  expect(result.current.settings).toEqual(settings);
  expect(result.current.data).toEqual(confirmed);
});
