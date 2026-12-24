export interface DatasetRef {
  chatId: string;
  messageId: string;
  datasetId: string;
  scenario?: DatasetScenario;
}

export type Cell = string | number | null;

export interface DatasetColumn {
  name: string;
  kind: "number" | "text";
}

export type DatasetFilter =
  | { column: string; minimum: number; maximum: number }
  | { column: string; values: string[] };

export interface DatasetViewRequest {
  filters?: DatasetFilter[];
  chart?: { x: string; y: string } | null;
}

export interface DatasetRead {
  status: "started" | "completed" | "failed" | "no_match";
  columns: DatasetColumn[];
  view: {
    rows: Cell[][];
    points: [string | number, number][];
  } | null;
  text_options: Record<string, string[]> | null;
  number_bounds: Record<string, [number, number] | null> | null;
  error: string | null;
}

export interface DatasetScenario extends DatasetViewRequest {
  metric: string | null;
  group: string | null;
  discount: number;
}
export interface DatasetResult {
  message_id: string;
  dataset_id: string;
  scenario: DatasetScenario;
  rows: number;
  total: number;
  adjusted: number;
  groups: Record<string, number>;
}
