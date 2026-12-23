import type { Message } from "../../../entities/message";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, CalendarDays, Lock } from "lucide-react";
import { planQuery, type PlanRef } from "../../../entities/project-planner";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardFooter,
} from "../../../shared/ui";
export function PlannerCard({
  message,
  onOpen,
}: {
  message: Message;
  onOpen: (ref: PlanRef) => void;
}) {
  const inspect = message.inspect_payload;
  if (
    message.payload?.decision.status !== "matched" ||
    inspect?.app_id !== "project_planner"
  )
    return null;
  return (
    <PlanCardBody
      target={{
        chatId: message.chat_id,
        messageId: message.id,
        planId: inspect.instance_id,
      }}
      onOpen={onOpen}
    />
  );
}

function PlanCardBody({
  target,
  onOpen,
}: {
  target: PlanRef;
  onOpen: (ref: PlanRef) => void;
}) {
  const { data } = useQuery(planQuery(target));
  const frozen = data?.is_frozen;
  return (
    <Card className="w-full max-w-sm gap-3 py-4">
      <CardContent className="flex items-center gap-3 px-4">
        <span className="grid size-9 place-items-center rounded-lg bg-muted">
          <CalendarDays className="size-5" aria-hidden />
        </span>
        <div className="flex-1">
          <h3 className="text-sm font-medium">Project Planner</h3>
          <p className="text-xs text-muted-foreground">
            {frozen ? "План готов" : "План проекта"}
          </p>
        </div>
        {frozen && (
          <Badge variant="outline">
            <Lock aria-hidden />
            Только чтение
          </Badge>
        )}
      </CardContent>
      <CardFooter className="justify-end px-4">
        <Button size="sm" onClick={() => onOpen(target)}>
          {frozen ? "Посмотреть" : "Открыть план"}
          <ArrowRight aria-hidden />
        </Button>
      </CardFooter>
    </Card>
  );
}
