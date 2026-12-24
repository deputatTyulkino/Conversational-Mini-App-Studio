import { PlannerCard } from "../../../features/manage-planner";
import { useOpenedPlanStore } from "../../../entities/project-planner";
import { PlannerPanel } from "./planner/planner-panel";
import { useEffect, useLayoutEffect, useMemo, useRef } from "react";
import {
  MessageItem,
  TypingIndicator,
  useMessages,
} from "../../../entities/message";
import {
  hasResearchBoard,
  ResearchBoardMessageCard,
} from "../../../entities/research-board";
import { chatScope } from "../../../features/attach-files";
import { MessageAttachments } from "../../../features/download-attachment";
import { useEditMessage } from "../../../features/edit-message";
import {
  DataExplorerMessageCard,
  useOpenedDatasetStore,
} from "../../../features/open-data-explorer";
import { useOpenedBoardStore } from "../../../features/open-research-board";
import {
  MessageComposer,
  useSendMessage,
  type ComposerPayload,
} from "../../../features/send-message";
import { getErrorMessage } from "../../../shared/api";
import { Button } from "../../../shared/ui";
import { DataExplorerPanel } from "./data-explorer-panel";

type ChatThreadProps = {
  chatId: string;
};

export function ChatThread({ chatId }: ChatThreadProps) {
  const {
    messages,
    isPending,
    isError,
    error,
    hasNextPage,
    isFetchingNextPage,
    fetchNextPage,
    refetch,
  } = useMessages(chatId);
  const { send, retry, discard, isPending: sending } = useSendMessage(chatId);
  const {
    edit,
    error: editError,
    reset: resetEdit,
    isPending: editing,
  } = useEditMessage(chatId);
  const planner = useOpenedPlanStore((state) =>
    state.ref?.chatId === chatId ? state.ref : null,
  );
  const openPlanner = useOpenedPlanStore((state) => state.open);
  const closePlanner = useOpenedPlanStore((state) => state.close);
  const mountedChat = useRef<string | null>(null);
  useEffect(() => {
    mountedChat.current = chatId;
    return () => {
      mountedChat.current = null;
      queueMicrotask(() => {
        if (
          mountedChat.current !== chatId &&
          useOpenedPlanStore.getState().ref?.chatId === chatId
        )
          closePlanner();
      });
    };
  }, [chatId, closePlanner]);
  const openBoard = useOpenedBoardStore((state) => state.open);
  const scrollRef = useRef<HTMLDivElement>(null);
  const topRef = useRef<HTMLDivElement>(null);
  const anchor = useRef<{ height: number; top: number } | null>(null);

  const firstId = messages?.[0]?.id;
  const lastId = messages?.[messages.length - 1]?.id;
  const busy = sending || editing;

  const lastUserId = useMemo(() => {
    if (!messages) return undefined;
    for (let index = messages.length - 1; index >= 0; index -= 1) {
      const message = messages[index];
      if (message.role === "user" && !message.client_state) return message.id;
    }
    return undefined;
  }, [messages]);

  useLayoutEffect(() => {
    const element = scrollRef.current;
    if (!element) return;
    if (anchor.current) {
      element.scrollTop =
        element.scrollHeight - anchor.current.height + anchor.current.top;
      anchor.current = null;
      return;
    }
    element.scrollTop = element.scrollHeight;
  }, [firstId, lastId, busy]);

  useEffect(() => {
    if (!isFetchingNextPage) anchor.current = null;
  }, [isFetchingNextPage]);

  useEffect(() => {
    const target = topRef.current;
    const root = scrollRef.current;
    if (!target || !root || !hasNextPage) return;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting && !isFetchingNextPage) {
          anchor.current = { height: root.scrollHeight, top: root.scrollTop };
          void fetchNextPage();
        }
      },
      { root, rootMargin: "200px 0px 0px 0px" },
    );
    observer.observe(target);
    return () => observer.disconnect();
  }, [hasNextPage, isFetchingNextPage, fetchNextPage]);

  const handleSend = (payload: ComposerPayload) => {
    resetEdit();
    send(payload);
  };

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div ref={scrollRef} className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-6 md:px-6">
          <div ref={topRef} aria-hidden />
          {isFetchingNextPage && (
            <p
              role="status"
              className="text-center text-sm text-muted-foreground"
            >
              Загружаю историю…
            </p>
          )}
          {isPending && (
            <p
              role="status"
              className="py-10 text-center text-muted-foreground"
            >
              Загрузка…
            </p>
          )}
          {isError && (
            <div
              role="alert"
              className="flex flex-col items-center gap-3 py-10 text-center"
            >
              <p className="text-muted-foreground">
                {getErrorMessage(error, "Не удалось загрузить сообщения.")}
              </p>
              <Button variant="outline" onClick={() => refetch()}>
                Повторить
              </Button>
            </div>
          )}
          {messages?.length === 0 && (
            <p className="py-10 text-center text-muted-foreground">
              В этом чате пока нет сообщений.
            </p>
          )}
          {messages?.map((message) => (
            <MessageItem
              key={message.id}
              message={message}
              editable={message.id === lastUserId}
              onEdit={edit}
              onRetrySend={retry}
              onDiscard={discard}
              renderAttachments={(attachments) => (
                <MessageAttachments
                  attachments={attachments}
                  className="w-80 max-w-full"
                />
              )}
              renderExtras={(item) =>
                item.dataset_result ? (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      const result = item.dataset_result!;
                      useOpenedDatasetStore
                        .getState()
                        .open({
                          chatId: item.chat_id,
                          messageId: result.message_id,
                          datasetId: result.dataset_id,
                          scenario: result.scenario,
                        });
                    }}
                  >
                    Продолжить анализ
                  </Button>
                ) : hasResearchBoard(item) ? (
                  <ResearchBoardMessageCard message={item} onOpen={openBoard} />
                ) : item.payload?.decision.app_id === "data_explorer" ? (
                  <DataExplorerMessageCard message={item} />
                ) : item.payload?.decision.app_id === "project_planner" ? (
                  <PlannerCard message={item} onOpen={openPlanner} />
                ) : null
              }
            />
          ))}
          {busy && <TypingIndicator />}
        </div>
      </div>

      <div className="mx-auto w-full max-w-3xl px-4 pb-[max(1rem,env(safe-area-inset-bottom))] md:px-6">
        {editError && (
          <p role="alert" className="pb-2 text-sm text-destructive">
            {getErrorMessage(editError, "Не удалось изменить сообщение.")}
          </p>
        )}
        <MessageComposer
          scope={chatScope(chatId)}
          onSend={handleSend}
          disabled={busy}
        />
      </div>
      <DataExplorerPanel chatId={chatId} />
      <PlannerPanel target={planner} onClose={closePlanner} />
    </div>
  );
}
