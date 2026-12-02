/** Download helpers for CSV/JSON exports (server-formatted, client-triggered). */

import { compute } from "@/core/compute";
import * as repo from "@/core/repo";

export function downloadBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

export async function exportItemsCsv(periodId: string): Promise<void> {
  const [items, period] = await Promise.all([repo.listItems(periodId), repo.getPeriod(periodId)]);
  const blob = await compute.exportItems(
    items.map((item) => ({
      id: item.id,
      bucket: item.bucket,
      status: item.status,
      owner: item.owner,
      due_date: item.due_date,
      notes: item.notes,
      two_b: item.two_b,
      books: item.books,
    })),
  );
  downloadBlob(blob, `items-${period.gstin}-${period.fp}.csv`);
}

export async function exportIms(periodId: string, format: "csv" | "json"): Promise<void> {
  const [period, invoices] = await Promise.all([
    repo.getPeriod(periodId),
    repo.listInvoices(periodId),
  ]);
  const blob = await compute.imsExport(
    {
      gstin: period.gstin,
      period_fp: period.fp,
      ims: invoices.filter((invoice) => invoice.source === "ims"),
      books: invoices.filter((invoice) => invoice.source === "books"),
    },
    format,
  );
  downloadBlob(blob, format === "json" ? "ims_actions.json" : "ims_actions.csv");
}

export async function exportRule37a(gstinId: string): Promise<void> {
  const gstin = await repo.getGstinRow(gstinId);
  if (!gstin) throw new Error("GSTIN not found");
  const [books, statuses] = await Promise.all([
    repo.listBooksForGstin(gstinId),
    repo.listStatuses(gstinId),
  ]);
  const blob = await compute.rule37aExport({
    gstin: gstin.gstin,
    books,
    statuses: statuses.map((status) => ({
      supplier_gstin: status.supplier_gstin,
      supplier_name: status.supplier_name,
      fp: status.fp,
      status: status.status,
      filed_date: status.filed_date,
    })),
  });
  downloadBlob(blob, `rule37a-${gstin.gstin}.csv`);
}
