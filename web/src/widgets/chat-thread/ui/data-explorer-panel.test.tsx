// @vitest-environment jsdom
import userEvent from "@testing-library/user-event";
import { StrictMode } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import {
  openDatasetFromMessage,
  dataExplorerApi,
  type DatasetRead,
} from "../../../entities/data-explorer";
import { ChatThread } from "./chat-thread";

vi.mock("../../../entities/message", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../../../entities/message")>()),
  useMessages: () => ({
    messages: [
      {
        id: "assistant",
        chat_id: "chat",
        role: "assistant",
        content: "Таблица",
        attachments: [],
        payload: {
          type: "route",
          decision: { status: "matched", app_id: "data_explorer" },
        },
        inspect_payload: { app_id: "data_explorer", instance_id: "dataset" },
      },
    ],
  }),
}));
vi.mock("../../../features/send-message", () => ({
  useSendMessage: () => ({}),
  MessageComposer: () => null,
}));
vi.mock("../../../features/edit-message", () => ({
  useEditMessage: () => ({}),
}));

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

it("opens from the chat, previews the chart and filters, and restores the confirmed rows on failure", async () => {
  vi.stubGlobal(
    "ResizeObserver",
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
  // jsdom does not lay out the responsive chart container.
  vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockReturnValue(
    new DOMRect(0, 0, 640, 256),
  );
  const data: DatasetRead = {
    status: "completed",
    columns: [
      { name: "Регион", kind: "text" },
      { name: "Сумма", kind: "number" },
    ],
    view: {
      rows: [
        ["Урал", 0],
        ["Юг", 3],
      ],
      points: [],
    },
    text_options: { Регион: ["Урал", "Юг"] },
    number_bounds: { Сумма: [0, 3] },
    error: null,
  };
  vi.spyOn(dataExplorerApi, "getDataset").mockResolvedValue(data);
  let rejectFilter!: (error: Error) => void;
  const update = vi
    .spyOn(dataExplorerApi, "getView")
    .mockResolvedValueOnce({
      ...data,
      view: {
        rows: data.view!.rows,
        points: [
          ["Урал", 0],
          ["Юг", 3],
        ],
      },
    })
    .mockImplementationOnce(
      () =>
        new Promise((_resolve, reject) => {
          rejectFilter = reject;
        }),
    );
  render(
    <QueryClientProvider client={new QueryClient()}>
      <ChatThread chatId="chat" />
    </QueryClientProvider>,
  );
  const openButton = await screen.findByRole("button", {
    name: "Открыть таблицу",
  });
  await vi.waitFor(() =>
    expect(openButton.hasAttribute("disabled")).toBe(false),
  );
  fireEvent.click(openButton);
  const panel = within(
    await screen.findByRole("dialog", { name: "Data Explorer" }),
  );
  const table = () => within(panel.getByRole("table", { name: "Данные CSV" }));
  expect(table().getByText("0")).toBeDefined();
  const viewport = panel.getByRole("region", {
    name: "Область прокрутки таблицы",
  });
  expect(within(viewport).getByRole("table")).toBeDefined();
  expect(
    within(viewport).queryByRole("button", { name: "Вернуться в чат" }),
  ).toBeNull();
  fireEvent.change(panel.getByLabelText("Показатель"), {
    target: { value: "Сумма" },
  });
  fireEvent.change(panel.getByLabelText("Группировка"), {
    target: { value: "Регион" },
  });
  fireEvent.change(panel.getByRole("slider", { name: /Скидка/ }), {
    target: { value: "10" },
  });
  expect(table().getByText("2.7")).toBeDefined();
  fireEvent.change(panel.getByLabelText("Группировка"), {
    target: { value: "" },
  });
  fireEvent.change(panel.getByLabelText("Показатель"), {
    target: { value: "" },
  });
  fireEvent.click(panel.getByText("Фильтры и оси графика"));
  fireEvent.change(panel.getByRole("combobox", { name: "Ось Y" }), {
    target: { value: "Сумма" },
  });
  await panel.findByText("Сумма по Регион", { selector: "figcaption" });
  await panel.findByText("Строк: 2");
  const region = panel.getByRole("combobox", { name: "Регион" });
  expect(within(region).getByText("—")).toBeDefined();
  const user = userEvent.setup();
  await user.click(region);
  await user.click(await screen.findByRole("option", { name: "Урал" }));
  await user.keyboard("{Escape}");
  expect(table().queryByText("Юг")).toBeNull();
  await vi.waitFor(() => expect(update).toHaveBeenCalledTimes(2));
  await act(async () => rejectFilter(new Error("failed")));
  expect(await panel.findByRole("alert")).toBeDefined();
  expect(table().getByText("Юг")).toBeDefined();
  update.mockImplementation(async (_ref, settings) => ({
    ...data,
    view: {
      ...data.view!,
      rows: settings.filters?.length ? [["Урал", 0]] : data.view!.rows,
    },
  }));
  await user.click(region);
  await user.click(await screen.findByRole("option", { name: "Урал" }));
  await user.click(await screen.findByRole("option", { name: "—" }));
  await user.keyboard("{Escape}");
  expect(within(region).getByText("—")).toBeDefined();
  expect(table().getByText("Юг")).toBeDefined();
  expect(update.mock.lastCall?.[1].filters).toEqual([]);
  const savedMessage = {
    id: "saved",
    chat_id: "chat",
    created_at: new Date().toISOString(),
    content: "Итог Data Explorer",
    attachments: [],
    payload: null,
  };
  const submit = vi
    .spyOn(dataExplorerApi, "submitResult")
    .mockResolvedValue({
      user_message: { ...savedMessage, id: "return", role: "user" },
      assistant_message: { ...savedMessage, role: "assistant" },
    });
  await user.selectOptions(panel.getByLabelText("Показатель"), "Сумма");
  expect(panel.getByLabelText("Предпросмотр итога").textContent).toContain(
    "Сумма: 3",
  );
  await user.click(panel.getByRole("button", { name: "Вернуть итог в чат" }));
  expect(submit).toHaveBeenCalledOnce();
  expect(submit.mock.lastCall?.[1]).toMatchObject({
    metric: "Сумма",
    discount: 10,
    filters: [],
  });
  await vi.waitFor(() =>
    expect(screen.queryByRole("dialog", { name: "Data Explorer" })).toBeNull(),
  );
});

it("opens a newly routed dataset on chat mount while its CSV is still processing", async () => {
  vi.spyOn(dataExplorerApi, "getDataset").mockResolvedValue({
    status: "started",
    columns: [],
    view: null,
    error: null,
    number_bounds: null,
    text_options: null,
  });
  openDatasetFromMessage({
    id: "assistant",
    chat_id: "chat",
    role: "assistant",
    payload: { decision: { status: "matched", app_id: "data_explorer" } },
    inspect_payload: { app_id: "data_explorer", instance_id: "dataset" },
  });
  render(
    <StrictMode>
      <QueryClientProvider client={new QueryClient()}>
        <ChatThread chatId="chat" />
      </QueryClientProvider>
    </StrictMode>,
  );
  await act(async () => {});
  expect(
    await screen.findByRole("dialog", { name: "Data Explorer" }),
  ).toBeDefined();
});

it("opens a newly routed project plan on chat mount without clicking a card", async () => {
  const { openPlanFromMessage, planQuery } =
    await import("../../../entities/project-planner");
  const target = { chatId: "chat", messageId: "assistant", planId: "plan" };
  const client = new QueryClient();
  client.setQueryData(planQuery(target).queryKey, {
    id: "plan",
    is_frozen: false,
    tasks: [],
    conflict_count: 0,
    summary: {
      project_interval: null,
      latest_task_end: null,
      remaining_days: null,
      conflicts: [],
    },
  });
  openPlanFromMessage({
    id: target.messageId,
    chat_id: target.chatId,
    role: "assistant",
    payload: { decision: { status: "matched", app_id: "project_planner" } },
    inspect_payload: { app_id: "project_planner", instance_id: target.planId },
  });
  render(
    <StrictMode>
      <QueryClientProvider client={client}>
        <ChatThread chatId="chat" />
      </QueryClientProvider>
    </StrictMode>,
  );
  expect(
    await screen.findByRole("dialog", { name: "Project Planner" }),
  ).toBeDefined();
  expect(screen.getByRole("button", { name: "Установить даты" })).toBeDefined();
});
