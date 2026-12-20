import type { Message } from "../../../entities/message";
import type { PlanRef } from "../../../entities/project-planner";
import { Button, Card, CardContent, CardFooter } from "../../../shared/ui";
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
    <Card className="w-full max-w-sm">
      <CardContent>
        <h3 className="font-medium">Project Planner</h3>
      </CardContent>
      <CardFooter className="justify-end">
        <Button
          size="sm"
          onClick={() =>
            onOpen({
              chatId: message.chat_id,
              messageId: message.id,
              planId: inspect.instance_id,
            })
          }
        >
          Открыть план
        </Button>
      </CardFooter>
    </Card>
  );
}
