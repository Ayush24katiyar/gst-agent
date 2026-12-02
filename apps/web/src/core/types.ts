export interface Invoice {
  id: string;
  source: "2B" | "books" | "ims";
  source_row: number;
  supplier_gstin: string;
  supplier_name: string | null;
  invoice_number: string;
  invoice_number_normalised: string;
  invoice_date: string;
  taxable_value: number;
  igst: number;
  cgst: number;
  sgst: number;
  cess: number;
  document_type: string;
  table_name: string | null;
  itc_available: string | null;
  ims_action: string | null;
  /** Set once the record is stored in the workspace (return period MMYYYY). */
  period?: string;
}

export interface Pair {
  id: string;
  bucket: Bucket;
  tier: number;
  score: number;
  reason_codes: string[];
  reason: string;
  confidence: "high" | "medium" | "low";
  two_b: Invoice | null;
  books: Invoice[];
}

export type Bucket =
  | "matched"
  | "matched_with_differences"
  | "2b_only"
  | "books_only";

export interface Item {
  id: string;
  bucket: Bucket;
  status: string;
  owner: string | null;
  due_date: string | null;
  notes: string | null;
  created_at: string;
  pair: Pair | null;
  two_b: Invoice | null;
  books: Invoice[];
}

export interface Client {
  id: string;
  name: string;
  gstin_count: number;
  period_count: number;
}

export interface PeriodRef {
  id: string;
  fp: string;
  client_id?: string;
}

export interface Gstin {
  id: string;
  gstin: string;
  periods: PeriodRef[];
}

export interface PeriodDetail {
  id: string;
  fp: string;
  client_id: string;
  client_name: string;
  gstin_id: string;
  gstin: string;
}

export interface DashboardPeriod {
  id: string;
  fp: string;
  client_id: string;
  client_name: string;
  gstin: string;
  items: { total: number; open: number; by_bucket: Record<string, number> };
  invoices: { "2B": number; books: number; ims: number };
  safe_amount: number;
}

export interface Dashboard {
  totals: { clients: number; periods: number; open_items: number; safe_amount: number };
  periods: DashboardPeriod[];
}

export interface UploadRow {
  id: string;
  kind: "2b" | "books" | "ims";
  filename: string;
  checksum: string;
  uploaded_at: string;
  records: number;
}

export interface Claim {
  id: string;
  planned_credit: number;
  safe_amount: number;
  warning: string;
  created_at: string;
}

export interface MatchRunRow {
  id: string;
  created_at: string;
  document_count: number;
}

export interface Summary {
  period: {
    id: string;
    fp: string;
    client_id: string;
    client_name: string;
    gstin_id: string;
    gstin: string;
  };
  uploads: UploadRow[];
  invoices: {
    "2B": number;
    books: number;
    ims: number;
    safe_amount: number;
  };
  items: {
    total: number;
    open: number;
    by_bucket: Record<string, number>;
    by_status: Record<string, number>;
  };
  runs: MatchRunRow[];
  last_run: (MatchRunRow & {
    decisions: number;
    review_queue: number;
    items: number;
  }) | null;
  claims: Claim[];
}

export type ImsActionType = "ACCEPT" | "REJECT" | "PENDING";

export interface ImsActionRow {
  ims_row: number;
  action: ImsActionType;
  existing_action: string | null;
  changed: boolean;
  needs_review: boolean;
  confidence: "high" | "medium" | "low";
  reason_codes: string[];
  reason: string;
  ims: Invoice;
  books: Invoice[];
}

export interface ImsFollowUp {
  books_row: number;
  reason_codes: string[];
  reason: string;
  message: string;
  books: Invoice;
}export interface ImsPlan {
  summary: {
    actions: { accept: number; reject: number; pending: number; needs_review: number };
    follow_ups: number;
    safe_itc: number;
    pending_itc: number;
    rejected_itc: number;
    action_window_note: string;
  };
  actions: ImsActionRow[];
  follow_ups: ImsFollowUp[];
}

export type Rule37aState = "safe" | "reversal_due" | "unknown";

export interface Rule37aSupplier {
  gstin: string;
  name: string | null;
  state: Rule37aState;
  total: number;
  months: string[];
  message: string;
}

export interface Rule37aTracker {
  gstin: string;
  status_uploaded: number;
  summary: {
    documents: number;
    states: Record<Rule37aState, number>;
    reversal_total: number;
    unknown_total: number;
    suppliers_unfiled: number;
    deadlines: Record<string, string>;
    note: string;
  };
  suppliers: Rule37aSupplier[];
  rows: {
    state: Rule37aState;
    deadline: string | null;
    reason_codes: string[];
    reason: string;
    invoice: {
      supplier_gstin: string;
      supplier_name: string | null;
      invoice_number: string;
      invoice_date: string;
      taxable_value: number;
      igst: number;
      cgst: number;
      sgst: number;
      cess: number;
      document_type: string;
      period: string;
    };
  }[];
}

export interface ItemEvent {
  id: string;
  actor: string;
  action: string;
  detail: Record<string, unknown>;
  created_at: string;
}

export const BUCKET_LABELS: Record<string, string> = {
  matched: "Matched",
  matched_with_differences: "Matched with differences",
  "2b_only": "In 2B, not in books",
  books_only: "In books, not in 2B",
};

export const STATUS_LABELS: Record<string, string> = {
  open: "Open",
  chased: "Chased",
  resolved: "Resolved",
  accepted: "Accepted",
  closed: "Closed",
};

/* ------------------------------------------------------------------------ */
/* Local storage entities (IndexedDB) — the browser is the database.         */
/* ------------------------------------------------------------------------ */

export interface ClientRow {
  id: string;
  name: string;
  created_at: string;
}

export interface GstinRow {
  id: string;
  client_id: string;
  gstin: string;
  created_at: string;
}

export interface PeriodRow {
  id: string;
  client_id: string;
  gstin_id: string;
  fp: string;
  created_at: string;
}

export interface UploadEntity {
  id: string;
  period_id: string;
  kind: "2b" | "books" | "ims";
  filename: string;
  checksum: string;
  uploaded_at: string;
  records: number;
}

/** A parsed record as returned by the compute API (no local id yet). */
export type ParsedInvoice = Omit<Invoice, "id"> & { period: string };

export interface InvoiceEntity extends Invoice {
  period_id: string;
  upload_id: string;
  period: string;
  created_at: string;
}

export interface RunEntity {
  id: string;
  period_id: string;
  created_at: string;
  document_count: number;
  decisions_count: number;
  review_queue: number;
  items_count: number;
}

export interface PairEntity {
  id: string;
  run_id: string;
  period_id: string;
  bucket: Bucket;
  tier: number;
  score: number;
  reason_codes: string[];
  reason: string;
  confidence: "high" | "medium" | "low";
  two_b_row: number | null;
  books_rows: number[];
}

export interface ItemPairMeta {
  bucket: Bucket;
  tier: number;
  score: number;
  reason_codes: string[];
  reason: string;
  confidence: "high" | "medium" | "low";
}

export interface ItemEntity {
  id: string;
  period_id: string;
  run_id: string;
  bucket: Bucket;
  status: string;
  owner: string | null;
  due_date: string | null;
  notes: string | null;
  created_at: string;
  two_b_row: number | null;
  books_rows: number[];
  pair: ItemPairMeta | null;
}

export interface EventEntity {
  id: string;
  item_id: string;
  actor: string;
  action: string;
  detail: Record<string, unknown>;
  created_at: string;
}

export interface ClaimEntity {
  id: string;
  period_id: string;
  planned_credit: number;
  safe_amount: number;
  warning: string;
  created_at: string;
}

export interface Status3bEntity {
  id: string;
  gstin_id: string;
  supplier_gstin: string;
  supplier_name: string | null;
  fp: string;
  status: string;
  filed_date: string | null;
  created_at: string;
}

/** Response of POST /api/match. */
export interface MatchResultPayload {
  decisions: {
    two_b_row: number;
    books_rows: number[];
    bucket: Bucket;
    tier: number;
    score: number;
    reason_codes: string[];
    reason: string;
    confidence: "high" | "medium" | "low";
  }[];
  items: { bucket: Bucket; two_b_row: number | null; books_rows: number[] }[];
  counts: { decisions: number; review_queue: number; items: number };
}

/** Payloads for the stateless compute endpoints. */
export interface ImsPayload {
  gstin: string;
  period_fp: string;
  ims: ParsedInvoice[];
  books: ParsedInvoice[];
}

export interface Rule37aPayload {
  gstin: string;
  books: ParsedInvoice[];
  statuses: {
    supplier_gstin: string;
    supplier_name: string | null;
    fp: string;
    status: string;
    filed_date: string | null;
  }[];
}

export interface WorkspaceBackup {
  version: 1;
  exported_at: string;
  stores: Record<string, unknown[]>;
}
