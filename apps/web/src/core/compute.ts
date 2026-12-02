/**
 * Typed client for the stateless compute API.
 *
 * These calls carry records to the server for parsing/matching and bring
 * results back; the API stores nothing.
 */

import type {
  ImsPayload,
  ImsPlan,
  Invoice,
  MatchResultPayload,
  ParsedInvoice,
  Rule37aPayload,
  Rule37aTracker,
} from "@/core/types";

const BASE = "/api";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function errorMessage(res: Response): Promise<string> {
  try {
    const body = (await res.json()) as { detail?: unknown };
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) {
      return body.detail
        .map((item) => (item as { msg?: string }).msg ?? "Invalid input")
        .join("; ");
    }
  } catch {
    /* non-JSON body */
  }
  return res.statusText;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  if (!res.ok) throw new ApiError(res.status, await errorMessage(res));
  return (await res.json()) as T;
}

async function requestBlob(path: string, init?: RequestInit): Promise<Blob> {
  const res = await fetch(`${BASE}${path}`, init);
  if (!res.ok) throw new ApiError(res.status, await errorMessage(res));
  return res.blob();
}

export interface ParseResult {
  checksum: string;
  count: number;
  records: ParsedInvoice[];
}

export interface StatusParseResult {
  checksum: string;
  count: number;
  records: {
    supplier_gstin: string;
    supplier_name: string | null;
    fp: string;
    status: string;
    filed_date: string | null;
  }[];
}

/** Records accepted by the API (stored invoices carry period at runtime). */
const asRecord = (invoice: Invoice): ParsedInvoice => invoice as ParsedInvoice;

export const compute = {
  async parse(kind: "2b" | "books" | "ims", file: File, expectedPeriod: string): Promise<ParseResult> {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(
      `${BASE}/parse/file?kind=${kind}&expected_period=${encodeURIComponent(expectedPeriod)}`,
      { method: "POST", body: form },
    );
    if (!res.ok) throw new ApiError(res.status, await errorMessage(res));
    return (await res.json()) as ParseResult;
  },

  async parseStatus3b(file: File): Promise<StatusParseResult> {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(`${BASE}/parse/status3b`, { method: "POST", body: form });
    if (!res.ok) throw new ApiError(res.status, await errorMessage(res));
    return (await res.json()) as StatusParseResult;
  },

  match(twoB: Invoice[], books: Invoice[]): Promise<MatchResultPayload> {
    return request("/match", {
      method: "POST",
      body: JSON.stringify({
        two_b: twoB.map(asRecord),
        books: books.map(asRecord),
      }),
    });
  },

  imsPlan(payload: ImsPayload): Promise<ImsPlan> {
    return request("/ims/plan", { method: "POST", body: JSON.stringify(payload) });
  },

  imsExport(payload: ImsPayload, format: "csv" | "json"): Promise<Blob> {
    return requestBlob(`/ims/export?format=${format}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },

  rule37aTracker(payload: Rule37aPayload): Promise<Rule37aTracker> {
    return request("/rule37a/tracker", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  rule37aExport(payload: Rule37aPayload): Promise<Blob> {
    return requestBlob("/rule37a/export", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },

  checkClaim(twoB: Invoice[], plannedCredit: number): Promise<{
    planned_credit: number;
    safe_amount: number;
    warning: string;
  }> {
    return request("/claims/check", {
      method: "POST",
      body: JSON.stringify({
        two_b: twoB.map(asRecord),
        planned_credit: plannedCredit,
      }),
    });
  },

  exportItems(items: {
    id: string;
    bucket: string;
    status: string;
    owner: string | null;
    due_date: string | null;
    notes: string | null;
    two_b: Invoice | null;
    books: Invoice[];
  }[]): Promise<Blob> {
    return requestBlob("/export/items", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        items: items.map((item) => ({
          ...item,
          two_b: item.two_b ? asRecord(item.two_b) : null,
          books: item.books.map(asRecord),
        })),
      }),
    });
  },
};
