import type { Invoice } from "@/core/types";
import { formatDate, formatINR } from "@/core/format";
import { cn } from "@/core/utils";

function total(i: Invoice): number {
  return i.taxable_value + i.igst + i.cgst + i.sgst + i.cess;
}

function Row({ label, a, b, money }: { label: string; a: string; b: string; money?: boolean }) {
  const differs = a !== b;
  return (
    <tr>
      <td className="w-40 px-3 py-2 text-xs font-medium uppercase tracking-wide text-slate-400">
        {label}
      </td>
      <td
        className={cn(
          "px-3 py-2 tnum",
          money ? "text-right" : "",
          differs ? "bg-amber-50 text-amber-900" : "text-slate-700",
        )}
      >
        {a}
      </td>
      <td
        className={cn(
          "px-3 py-2 tnum",
          money ? "text-right" : "",
          differs ? "bg-amber-50 text-amber-900" : "text-slate-700",
        )}
      >
        {b}
      </td>
    </tr>
  );
}

/** Side-by-side view of the 2B document and the matching books row(s). */
export function InvoiceCompare({
  twoB,
  books,
}: {
  twoB: Invoice | null;
  books: Invoice[];
}) {
  const book = books[0] ?? null;
  const grouped = books.length > 1;

  if (!twoB && !book) {
    return <p className="text-sm text-slate-500">No source document linked to this item.</p>;
  }

  return (
    <div className="overflow-hidden rounded-lg border border-slate-200">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
            <th className="px-3 py-2">Field</th>
            <th className="px-3 py-2">GSTR-2B</th>
            <th className="px-3 py-2">Purchase register</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          <Row label="Supplier GSTIN" a={twoB?.supplier_gstin || "—"} b={book?.supplier_gstin || "—"} />
          <Row label="Supplier" a={twoB?.supplier_name || "—"} b={book?.supplier_name || "—"} />
          <Row label="Invoice no." a={twoB?.invoice_number || "—"} b={book?.invoice_number || "—"} />
          <Row label="Invoice date" a={formatDate(twoB?.invoice_date)} b={formatDate(book?.invoice_date)} />
          <Row
            label="Taxable value"
            money
            a={formatINR(twoB?.taxable_value)}
            b={formatINR(book?.taxable_value)}
          />
          <Row label="IGST" money a={formatINR(twoB?.igst)} b={formatINR(book?.igst)} />
          <Row label="CGST" money a={formatINR(twoB?.cgst)} b={formatINR(book?.cgst)} />
          <Row label="SGST" money a={formatINR(twoB?.sgst)} b={formatINR(book?.sgst)} />
          <Row label="Cess" money a={formatINR(twoB?.cess)} b={formatINR(book?.cess)} />
          <Row
            label="Total"
            money
            a={formatINR(twoB ? total(twoB) : null)}
            b={formatINR(book ? total(book) : null)}
          />
          <Row label="Document type" a={twoB?.document_type || "—"} b={book?.document_type || "—"} />
          <Row label="ITC available" a={twoB?.itc_available || "—"} b={book?.itc_available || "—"} />
          <Row label="2B table" a={twoB?.table_name || "—"} b="—" />
        </tbody>
      </table>
      {grouped && (
        <p className="border-t border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-500">
          {books.length} books rows are grouped against this 2B document.
        </p>
      )}
    </div>
  );
}
