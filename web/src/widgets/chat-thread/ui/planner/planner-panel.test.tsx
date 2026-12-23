// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
import { planQuery, type Plan } from "../../../../entities/project-planner";
import { PlannerPanel } from "./planner-panel";

afterEach(cleanup);

it.each(["Установить даты", "Изменить даты", "Добавить задачу"])(
  "dismisses %s on its own backdrop and keeps the planner open",
  async (action) => {
    const target = { chatId: "chat", messageId: "message", planId: "plan" };
    const client = new QueryClient();
    client.setQueryData<Plan>(planQuery(target).queryKey, {
      id: "plan",
      is_frozen: false,
      tasks: [],
      conflict_count: 0,
      summary: {
        project_interval:
          action === "Установить даты"
            ? null
            : { start: "2026-01-01", end: "2026-01-30" },
        remaining_days: null,
        latest_task_end: null,
        conflicts: [],
      },
    });
    const close = vi.fn();
    const user = userEvent.setup();
    render(
      <QueryClientProvider client={client}>
        <PlannerPanel target={target} onClose={close} />
      </QueryClientProvider>,
    );
    await user.click(await screen.findByRole("button", { name: action }));
    const editor = await screen.findByRole("dialog", {
      name: action === "Добавить задачу" ? "Новая задача" : "Даты проекта",
    });
    const backdrop = document.querySelector<HTMLElement>(
      '[data-slot="dialog-overlay"]',
    );
    expect(backdrop).toBeTruthy();
    await user.click(backdrop!);
    await waitFor(() => expect(editor.isConnected).toBe(false));
    expect(
      screen.getByRole("dialog", { name: "Project Planner" }),
    ).toBeDefined();
    expect(close).not.toHaveBeenCalled();
  },
);

it("opens a submitted plan for viewing without edit or submit controls", async () => {
  const target = { chatId: "chat", messageId: "message", planId: "plan" };
  const client = new QueryClient();
  const interval = { start: "2026-01-01", end: "2026-01-30" };
  client.setQueryData<Plan>(planQuery(target).queryKey, {
    id: "plan",
    is_frozen: true,
    tasks: [{ id: "task", content: "Дизайн", interval, predecessor_ids: [] }],
    conflict_count: 0,
    summary: {
      project_interval: interval,
      remaining_days: 0,
      latest_task_end: interval.end,
      conflicts: [],
    },
  });
  render(
    <QueryClientProvider client={client}>
      <PlannerPanel target={target} onClose={vi.fn()} />
    </QueryClientProvider>,
  );
  await screen.findByText("Только чтение");
  expect(
    screen.queryByRole("button", {
      name: /Вернуть в чат|Изменить даты|Добавить задачу/,
    }),
  ).toBeNull();
  expect(
    screen.getByRole<HTMLButtonElement>("button", { name: "Дизайн" }).disabled,
  ).toBe(true);
  await userEvent
    .setup()
    .click(screen.getByRole("button", { name: "Зависимости" }));
  expect(
    screen.getByRole<HTMLButtonElement>("button", { name: /Дизайн/ }).disabled,
  ).toBe(true);
});
