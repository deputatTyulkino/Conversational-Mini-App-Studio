import { Loader2, Send } from "lucide-react";
import { useState } from "react";
import { cn } from "../../../shared/lib";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  Button,
} from "../../../shared/ui";

interface SubmitResultBarProps {
  unreviewed: number;
  pending: boolean;
  onSubmit: () => void;
}

export function SubmitResultBar({
  unreviewed,
  pending,
  onSubmit,
}: SubmitResultBarProps) {
  const [confirmOpen, setConfirmOpen] = useState(false);

  const handleClick = () => {
    if (pending) return;
    if (unreviewed > 0) setConfirmOpen(true);
    else onSubmit();
  };

  return (
    <div className="sticky bottom-0 mt-auto -mx-4 -mb-4 flex items-center justify-between gap-3 border-t bg-background p-3">
      <p className="text-sm text-muted-foreground">
        {unreviewed > 0
          ? `Не проверено связей: ${unreviewed}`
          : "Все связи проверены"}
      </p>
      <Button
        onClick={handleClick}
        aria-disabled={pending}
        aria-busy={pending}
        className={cn(pending && "opacity-60")}
      >
        {pending ? (
          <Loader2
            className="size-4 animate-spin motion-reduce:animate-none"
            aria-hidden
          />
        ) : (
          <Send className="size-4" aria-hidden />
        )}
        {pending ? "Отправляю…" : "Вернуть в чат"}
      </Button>

      <AlertDialog open={confirmOpen} onOpenChange={setConfirmOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Остались непроверенные связи</AlertDialogTitle>
            <AlertDialogDescription>
              Непроверенных связей: {unreviewed}. В сводку они попадут как
              непроверенные, а доска станет доступна только для чтения.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Продолжить проверку</AlertDialogCancel>
            <AlertDialogAction onClick={onSubmit}>
              Вернуть в чат
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
