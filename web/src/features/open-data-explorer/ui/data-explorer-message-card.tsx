import {
  useDataExplorer,
  datasetRefFromMessage,
  useOpenedDatasetStore,
} from "../../../entities/data-explorer";
import type { Message } from "../../../entities/message";
import { Button, Card, CardContent, CardFooter } from "../../../shared/ui";

export function DataExplorerMessageCard({ message }: { message: Message }) {
  const route = message.payload?.decision;
  const matched =
    message.role === "assistant" &&
    route?.status === "matched" &&
    route.app_id === "data_explorer";
  const ref = datasetRefFromMessage(message);
  const query = useDataExplorer(ref);
  const open = useOpenedDatasetStore((state) => state.open);
  if (!matched) return null;
  const ready = query.data?.status === "completed" && !!query.data.view;
  let description = "Загружаем таблицу…";
  if (!ref) description = "Для запуска нужен один CSV-файл.";
  else if (ready) description = "Таблица готова";
  else if (query.isError) description = "Не удалось загрузить таблицу.";
  else if (query.data?.status === "started") description = "Обрабатываем CSV…";
  else if (query.data)
    description = query.data.error ?? "Не удалось обработать CSV.";

  return (
    <Card className="w-full max-w-sm">
      <CardContent>
        <h3 className="text-sm font-medium">Data Explorer</h3>
        <p role="status" className="text-xs text-muted-foreground">
          {description}
        </p>
      </CardContent>
      <CardFooter className="justify-end">
        {query.isError && !ready ? (
          <Button
            size="sm"
            variant="outline"
            onClick={() => void query.refetch()}
          >
            Повторить
          </Button>
        ) : (
          <Button size="sm" disabled={!ready} onClick={() => ref && open(ref)}>
            Открыть таблицу
          </Button>
        )}
      </CardFooter>
    </Card>
  );
}
