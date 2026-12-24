// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  cleanup,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
import { researchBoardApi } from "../../../entities/research-board/api/research-board-api";
import { useResearchBoardStore } from "../../../entities/research-board/model/board-store";
import { Sheet, SheetContent, SheetTitle } from "../../../shared/ui";
import { ResearchBoardView } from "./research-board-view";

afterEach(() => {
  cleanup();
  useResearchBoardStore.setState({ boards: {} });
  vi.restoreAllMocks();
});

it("cancels or confirms deletion of the selected claim", async () => {
  const ref = { boardId: "board", chatId: "chat", messageId: "message" };
  const claim = {
    id: "claim",
    text: "Проверяемый тезис",
    origin: "manual",
    fragment_id: "fragment",
    start: 0,
    end: 1,
    confidence: 1,
    produced_by: "user",
    created_at: "2026-01-01",
  };
  useResearchBoardStore.setState({
    boards: {
      board: {
        meta: {
          app_id: "research_board",
          board_id: "board",
          chat_id: "chat",
          message_id: "message",
          revision: 3,
          status: "ready",
          is_frozen: false,
          created_at: "2026-01-01",
          updated_at: "2026-01-01",
        },
        claims: { claim },
        sources: {},
        fragments: {},
        evidence: {},
      },
    },
  });
  const remove = vi
    .spyOn(researchBoardApi, "deleteClaim")
    .mockResolvedValue({ board_id: "board", revision: 4 });
  const user = userEvent.setup();
  render(
    <QueryClientProvider client={new QueryClient()}>
      <Sheet open>
        <SheetContent>
          <SheetTitle>Research Board</SheetTitle>
          <ResearchBoardView boardRef={ref} />
        </SheetContent>
      </Sheet>
    </QueryClientProvider>,
  );
  const trash = screen.getByRole("button", { name: /Удалить утверждение:/ });
  await user.click(trash);
  expect(
    document.querySelector('[data-slot="alert-dialog-overlay"]')?.className,
  ).toContain("backdrop-blur-xs");
  await user.click(
    within(await screen.findByRole("alertdialog")).getByRole("button", {
      name: "Отмена",
    }),
  );
  expect(remove).not.toHaveBeenCalled();
  await user.click(trash);
  await user.click(
    within(await screen.findByRole("alertdialog")).getByRole("button", {
      name: "Удалить",
    }),
  );
  await waitFor(() =>
    expect(remove).toHaveBeenCalledExactlyOnceWith(ref, "claim", {
      expected_revision: 3,
      confirmed: true,
    }),
  );
  expect(screen.queryByRole("alertdialog")).toBeNull();
  expect(screen.getByText("Утверждения не найдены")).toBeDefined();
});
