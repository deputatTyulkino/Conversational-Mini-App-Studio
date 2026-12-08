import type { Evidence } from "../model/types";

export type LinkTone = "neutral" | "confirmed" | "contradiction" | "rejected";

export const getLinkTone = (
  evidence: Pick<Evidence, "relation" | "status">,
): LinkTone => {
  if (evidence.status === "rejected") return "rejected";
  if (evidence.status === "proposed") return "neutral";
  return evidence.relation === "supports" ? "confirmed" : "contradiction";
};

export const LINK_TONE_STYLES: Record<
  LinkTone,
  {
    border: string;
    stroke: string;
    text: string;
    label: string;
    dashed: boolean;
  }
> = {
  neutral: {
    border: "border-border",
    stroke: "stroke-muted-foreground",
    text: "text-muted-foreground",
    label: "Не проверена",
    dashed: false,
  },
  confirmed: {
    border: "border-green-600 dark:border-green-500",
    stroke: "stroke-green-600 dark:stroke-green-500",
    text: "text-green-700 dark:text-green-400",
    label: "Подтверждает",
    dashed: false,
  },
  contradiction: {
    border: "border-amber-500",
    stroke: "stroke-amber-500",
    text: "text-amber-700 dark:text-amber-400",
    label: "Противоречит",
    dashed: false,
  },
  rejected: {
    border: "border-red-600 dark:border-red-500",
    stroke: "stroke-red-600 dark:stroke-red-500",
    text: "text-red-700 dark:text-red-400",
    label: "Отклонена",
    dashed: true,
  },
};
