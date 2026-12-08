import type { Message } from "../../message";

export type Uuid = string;

export type BoardHostMessage = Pick<
  Message,
  "id" | "chat_id" | "payload" | "inspect_payload"
>;

export type BoardStatus = "analyzing" | "ready" | "failed";
export type EvidenceRelation = "supports" | "contradicts";
export type EvidenceStatus = "proposed" | "accepted" | "rejected";

export interface SubmitResultResponse {
  user_client_message_id: Uuid;
  assistant_client_message_id: Uuid;
  user_message: Message;
  assistant_message: Message;
  board: BoardRead;
}

export interface BoardRef {
  chatId: Uuid;
  messageId: Uuid;
  boardId: Uuid;
}

export interface BoardMeta {
  app_id: string;
  board_id: Uuid;
  chat_id: Uuid;
  message_id: Uuid;
  revision: number;
  status: BoardStatus;
  is_frozen: boolean;
  created_at: string;
  updated_at: string;
}

export interface BoardSummary {
  sources_total: number;
  claims_total: number;
  claims_supported: number;
  claims_contradicted: number;
  claims_mixed: number;
  claims_unsupported: number;
  evidence_supports: number;
  evidence_contradicts: number;
  evidence_unreviewed: number;
}

export interface BoardSummaryRead {
  app_id: string;
  board_id: Uuid;
  revision: number;
  status: BoardStatus;
  is_frozen: boolean;
  summary: BoardSummary;
}

export interface Source {
  id: Uuid;
  role: string;
  kind: string;
  name: string;
  attachment_id: Uuid | null;
  url: string | null;
}

export interface Fragment {
  id: Uuid;
  source_id: Uuid;
  order: number;
  paragraph_index: number;
  start: number;
  end: number;
  text: string;
  page: number | null;
}

export interface Claim {
  id: Uuid;
  text: string;
  origin: string;
  fragment_id: Uuid;
  start: number;
  end: number;
  confidence: number;
  produced_by: string;
  created_at: string;
}

export interface Evidence {
  id: Uuid;
  claim_id: Uuid;
  fragment_id: Uuid;
  relation: EvidenceRelation;
  origin: string;
  status: EvidenceStatus;
  confidence: number;
  scores: Record<string, number>;
  produced_by: string;
  created_at: string;
}

export interface BoardRead {
  meta: BoardMeta;
  summary: BoardSummary;
  unsupported_claim_ids: Uuid[];
  sources: Source[];
  fragments: Fragment[];
  claims: Claim[];
  evidence: Evidence[];
}

export interface AddClaimResult {
  revision: number;
  claim: Claim;
  evidence: Evidence[];
  fragments: Fragment[];
}

export interface SubmitResultBody {
  expected_revision: number;
  user_client_message_id: Uuid;
  assistant_client_message_id: Uuid;
}

export interface SubmitResultResponse {
  user_client_message_id: Uuid;
  assistant_client_message_id: Uuid;
  user_message: Message;
  assistant_message: Message;
  board: BoardRead;
}
