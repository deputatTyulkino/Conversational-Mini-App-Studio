import type { Evidence } from "../model/types";

export type ClaimTone =
  "none" | "pending" | "supported" | "contradicted" | "mixed" | "unsupported";

export const getClaimTone = (
  evidence: Pick<Evidence, "relation" | "status">[],
): ClaimTone => {
  if (evidence.length === 0) return "none";
  if (evidence.some((item) => item.status === "proposed")) return "pending";

  const accepted = evidence.filter((item) => item.status === "accepted");
  if (accepted.length === 0) return "unsupported";

  const supports = accepted.some((item) => item.relation === "supports");
  const contradicts = accepted.some((item) => item.relation === "contradicts");
  if (supports && contradicts) return "mixed";
  return supports ? "supported" : "contradicted";
};

export const CLAIM_TONE_STYLES: Record<
  ClaimTone,
  { accent: string; dot: string; text: string; label: string }
> = {
  none: {
    accent: "border-l-transparent",
    dot: "border border-muted-foreground/40",
    text: "text-muted-foreground",
    label: "Без связей",
  },
  pending: {
    accent: "border-l-muted-foreground/50",
    dot: "bg-muted-foreground/50",
    text: "text-muted-foreground",
    label: "На проверке",
  },
  supported: {
    accent: "border-l-green-600 dark:border-l-green-500",
    dot: "bg-green-600 dark:bg-green-500",
    text: "text-green-700 dark:text-green-400",
    label: "Подтверждено",
  },
  contradicted: {
    accent: "border-l-amber-500",
    dot: "bg-amber-500",
    text: "text-amber-700 dark:text-amber-400",
    label: "Есть противоречие",
  },
  mixed: {
    accent: "border-l-amber-500",
    dot: "bg-amber-500",
    text: "text-amber-700 dark:text-amber-400",
    label: "Смешанные данные",
  },
  unsupported: {
    accent: "border-l-red-600 dark:border-l-red-500",
    dot: "bg-red-600 dark:bg-red-500",
    text: "text-red-700 dark:text-red-400",
    label: "Без подтверждения",
  },
};

export const countClaimTones = (
  groups: { evidence: Pick<Evidence, "relation" | "status">[] }[],
): Record<ClaimTone, number> => {
  const counts: Record<ClaimTone, number> = {
    none: 0,
    pending: 0,
    supported: 0,
    contradicted: 0,
    mixed: 0,
    unsupported: 0,
  };
  for (const group of groups) counts[getClaimTone(group.evidence)] += 1;
  return counts;
};
