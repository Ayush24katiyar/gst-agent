import type {
  Client,
  Dashboard,
  Gstin,
  ImsPlan,
  Item,
  ItemEvent,
  Pair,
  PeriodDetail,
  Rule37aTracker,
  Summary,
} from "./types";

const BASE = "/api";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    let detail: unknown = res.statusText;
    try {
      const body = await res.json();
      if (body && typeof body.detail === "string") detail = body.detail;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, String(detail));
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

async function upload<T>(path: string, file: File): Promise<T> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${BASE}${path}`, { method: "POST", body: form });
  if (!res.ok) {
    let detail: unknown = res.statusText;
    try {
      const body = await res.json();
      if (body && typeof body.detail === "string") detail = body.detail;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, String(detail));
  }
  return (await res.json()) as T;
}

export const api = {
  listClients: () => request<Client[]>("/clients"),
  dashboard: () => request<Dashboard>("/dashboard"),
  createClient: (name: string) =>
    request<Client>("/clients", { method: "POST", body: JSON.stringify({ name }) }),
  deleteClient: (id: string) => request<void>(`/clients/${id}`, { method: "DELETE" }),

  clientGstins: (clientId: string) => request<Gstin[]>(`/clients/${clientId}/gstins`),
  addGstin: (clientId: string, gstin: string) =>
    request<Gstin>(`/clients/${clientId}/gstins`, {
      method: "POST",
      body: JSON.stringify({ gstin }),
    }),

  gstinPeriods: (gstinId: string) =>
    request<{ id: string; fp: string; client_id: string }[]>(`/gstins/${gstinId}/periods`),
  addPeriod: (gstinId: string, fp: string) =>
    request<{ id: string; fp: string }>(`/gstins/${gstinId}/periods`, {
      method: "POST",
      body: JSON.stringify({ fp }),
    }),

  period: (periodId: string) => request<PeriodDetail>(`/periods/${periodId}`),
  summary: (periodId: string) => request<Summary>(`/periods/${periodId}/summary`),
  items: (periodId: string, bucket?: string) =>
    request<Item[]>(
      `/periods/${periodId}/items${bucket ? `?bucket=${encodeURIComponent(bucket)}` : ""}`,
    ),
  item: (itemId: string) => request<Item>(`/items/${itemId}`),
  pairs: (periodId: string) => request<Pair[]>(`/periods/${periodId}/pairs`),
  updateItem: (itemId: string, patch: Record<string, unknown>) =>
    request<Item>(`/items/${itemId}`, {
      method: "PATCH",
      body: JSON.stringify(patch),
    }),
  itemEvents: (itemId: string) => request<ItemEvent[]>(`/items/${itemId}/events`),

  upload: (periodId: string, kind: "2b" | "books" | "ims", file: File) =>
    upload<{ upload_id: string; records: number; checksum: string }>(
      `/periods/${periodId}/uploads?kind=${kind}`,
      file,
    ),
  imsActions: (periodId: string) =>
    request<ImsPlan>(`/periods/${periodId}/ims/actions`, { method: "POST" }),
  imsExportUrl: (periodId: string, format: "csv" | "json") =>
    `${BASE}/periods/${periodId}/ims/actions/export?format=${format}`,

  rule37a: (gstinId: string) => request<Rule37aTracker>(`/gstins/${gstinId}/rule37a`),
  upload3bStatus: (gstinId: string, file: File) =>
    upload<{ gstin_id: string; records: number }>(
      `/gstins/${gstinId}/rule37a/status`,
      file,
    ),
  rule37aExportUrl: (gstinId: string) => `${BASE}/gstins/${gstinId}/rule37a/export`,
  runMatch: (periodId: string) =>
    request<{
      run_id: string;
      decisions: number;
      review_queue: number;
      items: number;
    }>(`/periods/${periodId}/match-runs`, { method: "POST" }),

  checkClaim: (periodId: string, plannedCredit: number) =>
    request<{ planned_credit: number; safe_amount: number; warning: string }>(
      `/periods/${periodId}/claims/check`,
      { method: "POST", body: JSON.stringify({ planned_credit: plannedCredit }) },
    ),
  claims: (periodId: string) =>
    request<{ id: string; planned_credit: number; safe_amount: number; warning: string; created_at: string }[]>(
      `/periods/${periodId}/claims`,
    ),

  exportUrl: (periodId: string) => `${BASE}/periods/${periodId}/export`,
};
