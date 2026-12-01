import type { Bucket, Item } from "./types";

const bucketVariant: Record<string, { label: string; className: string }> = {
  matched: { label: "Matched", className: "bg-emerald-50 text-emerald-700 ring-emerald-200" },
  matched_with_differences: {
    label: "Differences",
    className: "bg-amber-50 text-amber-800 ring-amber-200",
  },
  "2b_only": { label: "2B only", className: "bg-rose-50 text-rose-700 ring-rose-200" },
  books_only: { label: "Books only", className: "bg-sky-50 text-sky-700 ring-sky-200" },
};

export function BucketBadge({ bucket }: { bucket: string }) {
  const style = bucketVariant[bucket] ?? {
    label: bucket,
    className: "bg-slate-100 text-slate-600 ring-slate-200",
  };
  return (
    <span
      className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${style.className}`}
    >
      {style.label}
    </span>
  );
}

const statusVariant: Record<string, string> = {
  open: "bg-slate-100 text-slate-700 ring-slate-200",
  chased: "bg-sky-50 text-sky-700 ring-sky-200",
  resolved: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  accepted: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  closed: "bg-slate-100 text-slate-500 ring-slate-200",
};

export function StatusBadge({ status }: { status: string }) {
  const label = status.replace(/_/g, " ");
  return (
    <span
      className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium capitalize ring-1 ring-inset ${
        statusVariant[status] ?? "bg-slate-100 text-slate-600 ring-slate-200"
      }`}
    >
      {label}
    </span>
  );
}

const confidenceVariant: Record<string, string> = {
  high: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  medium: "bg-amber-50 text-amber-800 ring-amber-200",
  low: "bg-rose-50 text-rose-700 ring-rose-200",
};

export function ConfidenceBadge({ confidence }: { confidence: string }) {
  return (
    <span
      className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium capitalize ring-1 ring-inset ${
        confidenceVariant[confidence] ?? "bg-slate-100 text-slate-600 ring-slate-200"
      }`}
    >
      {confidence}
    </span>
  );
}

/** Short label for an item's document, used in tables. */
export function itemDocumentLabel(item: Item): string {
  const ref = item.two_b ?? item.books[0];
  if (!ref) return "—";
  return ref.invoice_number || ref.supplier_name || `Row ${ref.source_row}`;
}

export function itemSupplierLabel(item: Item): string {
  const ref = item.two_b ?? item.books[0];
  if (!ref) return "—";
  return ref.supplier_name || ref.supplier_gstin || "—";
}

export function itemAmount(item: Item): number | null {
  const ref = item.two_b ?? item.books[0];
  if (!ref) return null;
  return ref.taxable_value + ref.igst + ref.cgst + ref.sgst + ref.cess;
}

export const bucketOrder: Bucket[] = [
  "2b_only",
  "books_only",
  "matched_with_differences",
  "matched",
];
