export type Quantity = {
  evidence_id: string;
  field: string;
  value: number | null;
};
export type SavedClaim = {
  text: string;
  evidence_ids: string[];
  quantities: Quantity[];
};
export type Evidence = {
  tool: string;
  normalized_filters: Record<string, unknown>;
  denominator: Record<string, unknown>;
  row: Record<string, unknown> | null;
  warnings: string[];
  snapshot_id: string;
  metric_definitions: Record<string, string>;
  source_evidence_ids: string[];
  event_id: string;
};
export type Event = {
  id: string;
  name: string;
  arguments: Record<string, unknown>;
  result: {
    rows?: Record<string, unknown>[];
    denominator?: Record<string, unknown>;
    normalized_filters?: Record<string, unknown>;
    [key: string]: unknown;
  };
  duration_ms: number;
  error: { type: string; message: string } | null;
};
export type SavedRun = {
  model_requests?: Record<string, unknown>[];
  model_final?: unknown;
  id: string;
  question: string;
  status: string;
  snapshot_id: string;
  created_at: string;
  settings: Record<string, unknown> & { model: string };
  provenance?: {
    model: { digest: string; details?: { quantization_level?: string } };
    runtime: { version: string };
    model_details?: { quantization_level: string };
  };
  elapsed_ms: number;
  token_usage: number;
  invalid_calls_or_outputs: number;
  final: { status: string; answer: string; claims: SavedClaim[] } | null;
  events: Event[];
  evidence: Record<string, Evidence>;
  error?: { type: string; message: string };
  review_status: string;
  validation?: {
    checks: Record<string, boolean>;
    text_support_review: string;
    notes: string[];
  };
};
export type RunSummary = Pick<
  SavedRun,
  "id" | "question" | "status" | "created_at" | "elapsed_ms" | "review_status"
> & {
  model: string;
  outcome: string;
  title: string;
  kind: string;
  artifact: { bytes: number; sha256: string };
};
export type RunIndex = {
  status: string;
  runs: RunSummary[];
  reason?: string;
  snapshot_id?: string;
};
