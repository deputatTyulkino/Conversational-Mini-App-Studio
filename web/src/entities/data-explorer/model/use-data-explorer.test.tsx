// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, cleanup, renderHook } from "@testing-library/react";
import type { PropsWithChildren } from "react";
import { afterEach, expect, it, vi } from "vitest";
import { api } from "../../../shared/api";
import { useDataExplorer } from "./use-data-explorer";
import type { DatasetRead, DatasetRef } from "./types";

const ref: DatasetRef = {
  chatId: "chat",
  messageId: "reply",
  datasetId: "dataset",
};
const path = "/chats/chat/messages/reply/data-explorer/dataset";

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.restoreAllMocks();
});

it.each(["completed", "failed"] as const)(
  "stops polling after %s",
  async (terminal) => {
    vi.useFakeTimers();
    const client = new QueryClient();
    const get = vi
      .spyOn(api, "get")
      .mockResolvedValueOnce({
        data: { data: { status: "started" } },
      })
      .mockResolvedValue({ data: { data: { status: terminal } } });
    const { result, rerender } = renderHook(({ ref }) => useDataExplorer(ref), {
      initialProps: { ref: null as DatasetRef | null },
      wrapper: ({ children }: PropsWithChildren) => (
        <QueryClientProvider client={client}>{children}</QueryClientProvider>
      ),
    });
    expect(get).not.toHaveBeenCalled();
    rerender({ ref });
    await act(() => vi.advanceTimersByTimeAsync(1));
    expect(result.current.data?.status).toBe("started");
    expect(get).toHaveBeenCalledWith(path, { signal: expect.anything() });
    await act(() => vi.advanceTimersByTimeAsync(1501));
    expect(result.current.data?.status).toBe(terminal);
    await act(() => vi.advanceTimersByTimeAsync(5000));
    expect(get).toHaveBeenCalledTimes(2);
  },
);

it("requests a separate view for the selected filters and axes", async () => {
  const client = new QueryClient();
  const settings = {
    filters: [{ column: "region", values: ["Урал"] }],
    chart: { x: "region", y: "sales" },
  };
  const data: DatasetRead = {
    status: "completed",
    columns: [],
    view: { rows: [["Урал", 2]], points: [["Урал", 2]] },
    text_options: null,
    number_bounds: null,
    error: null,
  };
  const post = vi.spyOn(api, "post").mockResolvedValue({ data: { data } });
  const { result } = renderHook(() => useDataExplorer(ref, settings), {
    wrapper: ({ children }: PropsWithChildren) => (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    ),
  });
  await vi.waitFor(() => expect(result.current.data).toEqual(data));
  expect(post).toHaveBeenCalledWith(path + "/view", settings, {
    signal: expect.anything(),
  });
});
