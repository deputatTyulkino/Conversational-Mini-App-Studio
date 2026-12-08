import type { Message } from "./types";

export type RouteOutcome = "matched" | "ambiguous" | "none" | "error";

export function getRouteOutcome(message: Message): RouteOutcome | null {
  const decision = message.payload?.decision;
  if (!decision) return null;
  if (decision.fallback_reason === "router_error") return "error";
  if (decision.status === "matched" && decision.app_id) return "matched";
  if (decision.status === "ambiguous") return "ambiguous";
  return "none";
}
