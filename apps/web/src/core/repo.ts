/**
 * Local data service — the browser's repository layer.
 *
 * Every read/write the UI performs goes through these functions. They talk
 * only to IndexedDB; the compute API is called separately (see core/compute).
 */

import {
  clearAll,
  getAll,
  get,
  getByIndex,
  put,
  putMany,
  remove,
  removeByIndex,
  STORE_NAMES,
} from "@/core/db/database";
import type {
  Claim,
  ClaimEntity,
  Client,
  ClientRow,
  Dashboard,
  EventEntity,
  Gstin,
  GstinRow,
  Invoice,
  InvoiceEntity,
  Item,
  ItemEntity,
  ItemEvent,
  MatchResultPayload,
  Pair,
  PairEntity,
  ParsedInvoice,
  PeriodDetail,
  PeriodRef,
  PeriodRow,
  RunEntity,
  Status3bEntity,
  Summary,
  UploadEntity,
  UploadRow,
  WorkspaceBackup,
} from "@/core/types";

const nowIso = () => new Date().toISOString();

export function newId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) return crypto.randomUUID();
  return `${Date.now().toString(16)}-${Math.random().toString(16).slice(2)}`;
}

const byCreatedDesc = <T extends { created_at: string }>(a: T, b: T) =>
  b.created_at.localeCompare(a.created_at);

/* -------------------------------------------------------------------------- */
/* Clients and GSTINs                                                          */
/* -------------------------------------------------------------------------- */

export async function listClients(): Promise<Client[]> {
  const [clients, gstins, periods] = await Promise.all([
    getAll<ClientRow>("clients"),
    getAll<GstinRow>("gstins"),
    getAll<PeriodRow>("periods"),
  ]);
  return clients
    .map((client) => {
      const ownGstins = gstins.filter((g) => g.client_id === client.id);
      const gstinIds = new Set(ownGstins.map((g) => g.id));
      return {
        id: client.id,
        name: client.name,
        gstin_count: ownGstins.length,
        period_count: periods.filter((p) => gstinIds.has(p.gstin_id)).length,
      };
    })
    .sort((a, b) => a.name.localeCompare(b.name));
}

export async function createClient(name: string): Promise<Client> {
  const row: ClientRow = { id: newId(), name, created_at: nowIso() };
  await put("clients", row);
  return { id: row.id, name, gstin_count: 0, period_count: 0 };
}

export async function deleteClient(clientId: string): Promise<void> {
  const gstins = (await getAll<GstinRow>("gstins")).filter((g) => g.client_id === clientId);
  const gstinIds = new Set(gstins.map((g) => g.id));
  const periods = (await getAll<PeriodRow>("periods")).filter((p) => gstinIds.has(p.gstin_id));
  for (const period of periods) await deletePeriodData(period.id);
  for (const gstin of gstins) {
    await removeByIndex("status3b", "gstin_id", gstin.id);
    await remove("gstins", gstin.id);
  }
  for (const period of periods) await remove("periods", period.id);
  await remove("clients", clientId);
}

async function deletePeriodData(periodId: string): Promise<void> {
  const items = await getByIndex<ItemEntity>("items", "period_id", periodId);
  for (const item of items) await removeByIndex("events", "item_id", item.id);
  await removeByIndex("invoices", "period_id", periodId);
  await removeByIndex("uploads", "period_id", periodId);
  await removeByIndex("claims", "period_id", periodId);
  await removeByIndex("items", "period_id", periodId);
  await removeByIndex("pairs", "period_id", periodId);
  await removeByIndex("runs", "period_id", periodId);
}

export async function listClientGstins(clientId: string): Promise<Gstin[]> {
  const [gstins, periods] = await Promise.all([
    getByIndex<GstinRow>("gstins", "client_id", clientId),
    getAll<PeriodRow>("periods"),
  ]);
  return gstins.map((g) => ({
    id: g.id,
    gstin: g.gstin,
    periods: periods
      .filter((p) => p.gstin_id === g.id)
      .map<PeriodRef>((p) => ({ id: p.id, fp: p.fp, client_id: p.client_id })),
  }));
}

export async function addGstin(clientId: string, gstin: string): Promise<{ id: string; gstin: string }> {
  const row: GstinRow = { id: newId(), client_id: clientId, gstin, created_at: nowIso() };
  await put("gstins", row);
  return { id: row.id, gstin };
}

export async function getGstinRow(gstinId: string): Promise<GstinRow | undefined> {
  return get<GstinRow>("gstins", gstinId);
}

export async function listGstinPeriods(gstinId: string): Promise<PeriodRef[]> {
  const rows = await getByIndex<PeriodRow>("periods", "gstin_id", gstinId);
  return rows.map((p) => ({ id: p.id, fp: p.fp, client_id: p.client_id }));
}

export async function addPeriod(gstinId: string, fp: string): Promise<{ id: string; fp: string }> {
  const gstin = await get<GstinRow>("gstins", gstinId);
  if (!gstin) throw new Error("GSTIN not found");
  const row: PeriodRow = {
    id: newId(),
    client_id: gstin.client_id,
    gstin_id: gstinId,
    fp,
    created_at: nowIso(),
  };
  await put("periods", row);
  return { id: row.id, fp };
}

export async function getPeriodRow(periodId: string): Promise<PeriodRow | undefined> {
  return get<PeriodRow>("periods", periodId);
}

export async function getPeriod(periodId: string): Promise<PeriodDetail> {
  const period = await get<PeriodRow>("periods", periodId);
  if (!period) throw new Error("Period not found");
  const [client, gstin] = await Promise.all([
    get<ClientRow>("clients", period.client_id),
    get<GstinRow>("gstins", period.gstin_id),
  ]);
  return {
    id: period.id,
    fp: period.fp,
    client_id: period.client_id,
    client_name: client?.name ?? "",
    gstin_id: period.gstin_id,
    gstin: gstin?.gstin ?? "",
  };
}

/* -------------------------------------------------------------------------- */
/* Uploads and invoices                                                        */
/* -------------------------------------------------------------------------- */

export async function listUploads(periodId: string): Promise<UploadRow[]> {
  const rows = await getByIndex<UploadEntity>("uploads", "period_id", periodId);
  return rows
    .sort((a, b) => a.uploaded_at.localeCompare(b.uploaded_at))
    .map((u) => ({
      id: u.id,
      kind: u.kind,
      filename: u.filename,
      checksum: u.checksum,
      uploaded_at: u.uploaded_at,
      records: u.records,
    }));
}

export async function listInvoices(periodId: string): Promise<InvoiceEntity[]> {
  return getByIndex<InvoiceEntity>("invoices", "period_id", periodId);
}

/**
 * Store a parsed upload, replacing any previous upload of the same kind for
 * the period (re-uploading a corrected file should not double the rows).
 */
export async function replaceUpload(
  periodId: string,
  kind: UploadEntity["kind"],
  filename: string,
  checksum: string,
  records: ParsedInvoice[],
): Promise<{ upload_id: string; records: number; checksum: string }> {
  const period = await get<PeriodRow>("periods", periodId);
  const fp = period?.fp ?? "";
  const previous = (await getByIndex<UploadEntity>("uploads", "period_id", periodId)).filter(
    (u) => u.kind === kind,
  );
  for (const upload of previous) {
    await removeByIndex("invoices", "upload_id", upload.id);
    await remove("uploads", upload.id);
  }

  const upload: UploadEntity = {
    id: newId(),
    period_id: periodId,
    kind,
    filename,
    checksum,
    uploaded_at: nowIso(),
    records: records.length,
  };
  await put("uploads", upload);
  const createdAt = nowIso();
  const entities: InvoiceEntity[] = records.map((record) => ({
    ...record,
    id: newId(),
    period_id: periodId,
    upload_id: upload.id,
    period: record.period || fp,
    created_at: createdAt,
  }));
  await putMany("invoices", entities);
  return { upload_id: upload.id, records: entities.length, checksum };
}

/* -------------------------------------------------------------------------- */
/* Match runs, pairs and queue items                                           */
/* -------------------------------------------------------------------------- */

export async function listRuns(periodId: string): Promise<RunEntity[]> {
  const rows = await getByIndex<RunEntity>("runs", "period_id", periodId);
  return [...rows].sort(byCreatedDesc);
}

async function latestRun(periodId: string): Promise<RunEntity | undefined> {
  const runs = await listRuns(periodId);
  return runs[0];
}

const sameRows = (a: number[], b: number[]) =>
  a.length === b.length && [...a].sort().every((row, i) => row === [...b].sort()[i]);

export async function saveMatchRun(
  periodId: string,
  result: MatchResultPayload,
): Promise<{ run_id: string; decisions: number; review_queue: number; items: number }> {
  const invoices = await listInvoices(periodId);
  const runId = newId();
  const createdAt = nowIso();

  const pairs: PairEntity[] = result.decisions.map((decision) => ({
    id: newId(),
    run_id: runId,
    period_id: periodId,
    bucket: decision.bucket,
    tier: decision.tier,
    score: decision.score,
    reason_codes: decision.reason_codes,
    reason: decision.reason,
    confidence: decision.confidence,
    two_b_row: decision.two_b_row,
    books_rows: decision.books_rows,
  }));

  const items: ItemEntity[] = result.items.map((item) => {
    const decision = result.decisions.find(
      (d) => d.two_b_row === item.two_b_row && sameRows(d.books_rows, item.books_rows),
    );
    return {
      id: newId(),
      period_id: periodId,
      run_id: runId,
      bucket: item.bucket,
      status: "open",
      owner: null,
      due_date: null,
      notes: null,
      created_at: createdAt,
      two_b_row: item.two_b_row,
      books_rows: item.books_rows,
      pair: decision
        ? {
            bucket: decision.bucket,
            tier: decision.tier,
            score: decision.score,
            reason_codes: decision.reason_codes,
            reason: decision.reason,
            confidence: decision.confidence,
          }
        : null,
    };
  });

  const run: RunEntity = {
    id: runId,
    period_id: periodId,
    created_at: createdAt,
    document_count: invoices.length,
    decisions_count: result.counts.decisions,
    review_queue: result.counts.review_queue,
    items_count: result.counts.items,
  };

  await put("runs", run);
  await putMany("pairs", pairs);
  await putMany("items", items);
  return {
    run_id: runId,
    decisions: run.decisions_count,
    review_queue: run.review_queue,
    items: run.items_count,
  };
}

function rowsBySource(
  invoices: InvoiceEntity[],
  source: Invoice["source"],
): Map<number, Invoice> {
  const map = new Map<number, Invoice>();
  for (const invoice of invoices) {
    if (invoice.source === source) map.set(invoice.source_row, invoice);
  }
  return map;
}

function pairJson(
  pair: PairEntity,
  twoB: Map<number, Invoice>,
  books: Map<number, Invoice>,
): Pair {
  return {
    id: pair.id,
    bucket: pair.bucket,
    tier: pair.tier,
    score: pair.score,
    reason_codes: pair.reason_codes,
    reason: pair.reason,
    confidence: pair.confidence,
    two_b: pair.two_b_row != null ? (twoB.get(pair.two_b_row) ?? null) : null,
    books: pair.books_rows.map((row) => books.get(row)).filter(Boolean) as Invoice[],
  };
}

export async function listPairs(periodId: string): Promise<Pair[]> {
  const run = await latestRun(periodId);
  if (!run) return [];
  const invoices = await listInvoices(periodId);
  const twoB = rowsBySource(invoices, "2B");
  const books = rowsBySource(invoices, "books");
  const rows = (await getByIndex<PairEntity>("pairs", "run_id", run.id)).filter(
    (p) => p.period_id === periodId,
  );
  return rows.map((pair) => pairJson(pair, twoB, books));
}

function itemJson(
  item: ItemEntity,
  twoB: Map<number, Invoice>,
  books: Map<number, Invoice>,
): Item {
  const resolvedTwoB = item.two_b_row != null ? (twoB.get(item.two_b_row) ?? null) : null;
  const resolvedBooks = item.books_rows
    .map((row) => books.get(row))
    .filter(Boolean) as Invoice[];
  return {
    id: item.id,
    bucket: item.bucket,
    status: item.status,
    owner: item.owner,
    due_date: item.due_date,
    notes: item.notes,
    created_at: item.created_at,
    two_b: resolvedTwoB,
    books: resolvedBooks,
    pair: item.pair
      ? {
          id: item.id,
          ...item.pair,
          two_b: resolvedTwoB,
          books: resolvedBooks,
        }
      : null,
  };
}

export async function listItems(periodId: string, bucket?: string): Promise<Item[]> {
  const run = await latestRun(periodId);
  if (!run) return [];
  const invoices = await listInvoices(periodId);
  const twoB = rowsBySource(invoices, "2B");
  const books = rowsBySource(invoices, "books");
  const rows = (await getByIndex<ItemEntity>("items", "run_id", run.id)).filter(
    (item) => item.period_id === periodId && (!bucket || item.bucket === bucket),
  );
  return rows.map((item) => itemJson(item, twoB, books));
}

export async function getItem(itemId: string): Promise<Item> {
  const item = await get<ItemEntity>("items", itemId);
  if (!item) throw new Error("Item not found");
  const invoices = await listInvoices(item.period_id);
  return itemJson(item, rowsBySource(invoices, "2B"), rowsBySource(invoices, "books"));
}

export async function updateItem(
  itemId: string,
  patch: Partial<Pick<ItemEntity, "owner" | "status" | "notes" | "due_date">>,
): Promise<Item> {
  const item = await get<ItemEntity>("items", itemId);
  if (!item) throw new Error("Item not found");
  const fields = ["owner", "status", "notes", "due_date"] as const;
  const changed: string[] = [];
  const mutable = item as unknown as Record<string, string | null>;
  for (const field of fields) {
    if (!(field in patch)) continue;
    const oldValue = item[field] ?? null;
    const newValue = (patch[field] ?? null) || null;
    if (oldValue === newValue) continue;
    mutable[field] = newValue;
    changed.push(field);
  }
  if (changed.length > 0) {
    await put("items", item);
    const event: EventEntity = {
      id: newId(),
      item_id: item.id,
      actor: "local",
      action: "update",
      detail: { fields: changed.sort() },
      created_at: nowIso(),
    };
    await put("events", event);
  }
  const invoices = await listInvoices(item.period_id);
  return itemJson(item, rowsBySource(invoices, "2B"), rowsBySource(invoices, "books"));
}

export async function listItemEvents(itemId: string): Promise<ItemEvent[]> {
  const rows = await getByIndex<EventEntity>("events", "item_id", itemId);
  return [...rows]
    .sort((a, b) => a.created_at.localeCompare(b.created_at))
    .map((event) => ({
      id: event.id,
      actor: event.actor,
      action: event.action,
      detail: event.detail,
      created_at: event.created_at,
    }));
}

/* -------------------------------------------------------------------------- */
/* Claims (pre-filing checks)                                                  */
/* -------------------------------------------------------------------------- */

export async function listClaims(periodId: string): Promise<Claim[]> {
  const rows = await getByIndex<ClaimEntity>("claims", "period_id", periodId);
  return [...rows].sort(byCreatedDesc).map((claim) => ({
    id: claim.id,
    planned_credit: claim.planned_credit,
    safe_amount: claim.safe_amount,
    warning: claim.warning,
    created_at: claim.created_at,
  }));
}

export async function addClaim(
  periodId: string,
  result: { planned_credit: number; safe_amount: number; warning: string },
): Promise<Claim> {
  const row: ClaimEntity = {
    id: newId(),
    period_id: periodId,
    planned_credit: result.planned_credit,
    safe_amount: result.safe_amount,
    warning: result.warning,
    created_at: nowIso(),
  };
  await put("claims", row);
  return row;
}

/* -------------------------------------------------------------------------- */
/* Rule 37A supplier status                                                    */
/* -------------------------------------------------------------------------- */

export async function listStatuses(gstinId: string): Promise<Status3bEntity[]> {
  return getByIndex<Status3bEntity>("status3b", "gstin_id", gstinId);
}

export async function replaceStatuses(
  gstinId: string,
  records: {
    supplier_gstin: string;
    supplier_name: string | null;
    fp: string;
    status: string;
    filed_date: string | null;
  }[],
): Promise<{ records: number }> {
  await removeByIndex("status3b", "gstin_id", gstinId);
  const createdAt = nowIso();
  const rows: Status3bEntity[] = records.map((record) => ({
    id: newId(),
    gstin_id: gstinId,
    ...record,
    created_at: createdAt,
  }));
  await putMany("status3b", rows);
  return { records: rows.length };
}

/** Every books document uploaded under a GSTIN, across its periods. */
export async function listBooksForGstin(gstinId: string): Promise<InvoiceEntity[]> {
  const periods = await getByIndex<PeriodRow>("periods", "gstin_id", gstinId);
  const periodIds = new Set(periods.map((p) => p.id));
  const invoices = await getAll<InvoiceEntity>("invoices");
  return invoices.filter((i) => i.source === "books" && periodIds.has(i.period_id));
}

/* -------------------------------------------------------------------------- */
/* Derived views (summary and dashboard)                                       */
/* -------------------------------------------------------------------------- */

export async function getSummary(periodId: string): Promise<Summary> {
  const [period, invoices, uploads, runs, items, claims] = await Promise.all([
    getPeriod(periodId),
    listInvoices(periodId),
    listUploads(periodId),
    listRuns(periodId),
    getByIndex<ItemEntity>("items", "period_id", periodId),
    listClaims(periodId),
  ]);

  const byBucket: Record<string, number> = {};
  const byStatus: Record<string, number> = {};
  for (const item of items) {
    byBucket[item.bucket] = (byBucket[item.bucket] ?? 0) + 1;
    byStatus[item.status] = (byStatus[item.status] ?? 0) + 1;
  }

  const lastRun = runs[0];
  const safeAmount = invoices
    .filter((i) => i.source === "2B" && i.itc_available !== "N")
    .reduce((sum, i) => sum + i.igst + i.cgst + i.sgst + i.cess, 0);

  return {
    period: {
      id: period.id,
      fp: period.fp,
      client_id: period.client_id,
      client_name: period.client_name,
      gstin_id: period.gstin_id,
      gstin: period.gstin,
    },
    uploads,
    invoices: {
      "2B": invoices.filter((i) => i.source === "2B").length,
      books: invoices.filter((i) => i.source === "books").length,
      ims: invoices.filter((i) => i.source === "ims").length,
      safe_amount: safeAmount,
    },
    items: {
      total: items.length,
      open: items.filter((i) => i.status === "open").length,
      by_bucket: byBucket,
      by_status: byStatus,
    },
    runs: runs.map((run) => ({
      id: run.id,
      created_at: run.created_at,
      document_count: run.document_count,
    })),
    last_run: lastRun
      ? {
          id: lastRun.id,
          created_at: lastRun.created_at,
          document_count: lastRun.document_count,
          decisions: lastRun.decisions_count,
          review_queue: lastRun.review_queue,
          items: lastRun.items_count,
        }
      : null,
    claims,
  };
}

export async function getDashboard(): Promise<Dashboard> {
  const [clients, gstins, periods, invoices, items] = await Promise.all([
    getAll<ClientRow>("clients"),
    getAll<GstinRow>("gstins"),
    getAll<PeriodRow>("periods"),
    getAll<InvoiceEntity>("invoices"),
    getAll<ItemEntity>("items"),
  ]);

  const totals = { clients: clients.length, periods: periods.length, open_items: 0, safe_amount: 0 };
  const rows = periods.map((period) => {
    const client = clients.find((c) => c.id === period.client_id);
    const gstin = gstins.find((g) => g.id === period.gstin_id);
    const periodInvoices = invoices.filter((i) => i.period_id === period.id);
    const periodItems = items.filter((i) => i.period_id === period.id);
    const byBucket: Record<string, number> = {};
    for (const item of periodItems) byBucket[item.bucket] = (byBucket[item.bucket] ?? 0) + 1;
    const open = periodItems.filter((i) => i.status === "open").length;
    const safe = periodInvoices
      .filter((i) => i.source === "2B" && i.itc_available !== "N")
      .reduce((sum, i) => sum + i.igst + i.cgst + i.sgst + i.cess, 0);
    totals.open_items += open;
    totals.safe_amount += safe;
    return {
      id: period.id,
      fp: period.fp,
      client_id: period.client_id,
      client_name: client?.name ?? "",
      gstin: gstin?.gstin ?? "",
      items: { total: periodItems.length, open, by_bucket: byBucket },
      invoices: {
        "2B": periodInvoices.filter((i) => i.source === "2B").length,
        books: periodInvoices.filter((i) => i.source === "books").length,
        ims: periodInvoices.filter((i) => i.source === "ims").length,
      },
      safe_amount: safe,
    };
  });
  rows.sort((a, b) => (a.client_name + a.fp).localeCompare(b.client_name + b.fp));
  return { totals, periods: rows };
}

/* -------------------------------------------------------------------------- */
/* Backup and restore                                                          */
/* -------------------------------------------------------------------------- */

export async function exportWorkspace(): Promise<WorkspaceBackup> {
  const stores: Record<string, unknown[]> = {};
  for (const store of STORE_NAMES) stores[store] = await getAll(store);
  return { version: 1, exported_at: nowIso(), stores };
}

export async function importWorkspace(backup: WorkspaceBackup): Promise<void> {
  if (backup.version !== 1) throw new Error("Unsupported backup version");
  await clearAll();
  for (const store of STORE_NAMES) {
    const rows = (backup.stores[store] ?? []) as { id: string }[];
    await putMany(store, rows);
  }
}
