import { useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  CalendarDays,
  CheckCircle2,
  ClipboardCheck,
  Copy,
  Download,
  HelpCircle,
  XCircle,
} from "lucide-react";
import { exportRule37a } from "@/core/export";
import { useRule37a, useUpload3bStatus } from "@/features/rule37a/hooks";
import { formatDate, formatFp, formatINR, formatNumber } from "@/core/format";
import { cn } from "@/core/utils";
import type { Rule37aState, Rule37aTracker } from "@/core/types";
import { PageHeader } from "@/app/PageHeader";
import { Alert, EmptyState, Skeleton } from "@/shared/ui/feedback";
import { Button } from "@/shared/ui/button";
import { Card } from "@/shared/ui/card";
import { Stat } from "@/shared/ui/stat";
import { Table, Tbody, Td, Th, Thead, Tr } from "@/shared/ui/table";

const STATE_STYLES: Record<
  Rule37aState,
  { label: string; className: string; Icon: React.ComponentType<{ className?: string }> }
> = {
  safe: {
    label: "Safe",
    className: "bg-emerald-50 text-emerald-700 ring-emerald-200",
    Icon: CheckCircle2,
  },
  reversal_due: {
    label: "Reversal due",
    className: "bg-rose-50 text-rose-700 ring-rose-200",
    Icon: XCircle,
  },
  unknown: {
    label: "Verify on portal",
    className: "bg-amber-50 text-amber-800 ring-amber-200",
    Icon: HelpCircle,
  },
};

export function Rule37aPage() {
  const { gstinId = "" } = useParams();
  const { data: tracker, isLoading, isError, error } = useRule37a(gstinId);
  const upload = useUpload3bStatus(gstinId);
  const [busy, setBusy] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const [filter, setFilter] = useState<"all" | Rule37aState>("all");

  async function handleExport() {
    setExportError(null);
    try {
      await exportRule37a(gstinId);
    } catch (err) {
      setExportError(err instanceof Error ? err.message : String(err));
    }
  }

  async function handle(file: File | undefined) {
    if (!file) return;
    setBusy(true);
    setUploadError(null);
    try {
      await upload.mutateAsync(file);
    } catch (e) {
      setUploadError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  }

  if (isLoading) {
    return (
      <div className="px-4 py-4 sm:px-8 sm:py-6">
        <Skeleton className="h-8 w-72" />
        <Skeleton className="mt-6 h-64" />
      </div>
    );
  }

  return (
    <>
      <PageHeader
        title="Rule 37A tracker"
        description={
          tracker ? (
            <span className="font-mono text-xs">{tracker.gstin}</span>
          ) : (
            "Supplier GSTR-3B filing status vs claimed ITC"
          )
        }
        actions={
          <Link to={`/clients`}>
            <Button variant="outline">
              <ArrowLeft className="h-4 w-4" /> Clients
            </Button>
          </Link>
        }
      />

      <div className="space-y-6 px-4 py-4 sm:px-8 sm:py-6">
        {isError && (
          <Card>
            <EmptyState
              title="Could not load the tracker"
              description={error instanceof Error ? error.message : String(error)}
              icon={AlertTriangle}
            />
          </Card>
        )}

        {tracker && (
          <>
            <Alert title="What Rule 37A requires">
              {tracker.summary.note}
            </Alert>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Stat
                label="Reversal due"
                value={formatINR(tracker.summary.reversal_total)}
                hint={`${formatNumber(tracker.summary.states.reversal_due)} document(s)`}
                tone="danger"
                icon={<XCircle className="h-4 w-4" />}
              />
              <Stat
                label="Unfiled suppliers"
                value={formatNumber(tracker.summary.suppliers_unfiled)}
                hint="Need GSTR-3B before the deadline"
                tone="warning"
                icon={<AlertTriangle className="h-4 w-4" />}
              />
              <Stat
                label="Unknown status"
                value={formatINR(tracker.summary.unknown_total)}
                hint={`${formatNumber(tracker.summary.states.unknown)} document(s) to verify`}
                tone="default"
                icon={<HelpCircle className="h-4 w-4" />}
              />
              <Stat
                label="Deadlines"
                value={
                  Object.keys(tracker.summary.deadlines).length
                    ? Object.keys(tracker.summary.deadlines)[0]
                    : "—"
                }
                hint={
                  Object.entries(tracker.summary.deadlines)
                    .map(([fy, d]) => `${fy}: ${d}`)
                    .join(" · ") || undefined
                }
                tone="brand"
                icon={<CalendarDays className="h-4 w-4" />}
              />
            </div>

            <Card>
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-4">
                <div>
                  <h2 className="text-sm font-semibold text-slate-900">
                    Supplier GSTR-3B filing status
                  </h2>
                  <p className="text-sm text-slate-500">
                    Upload the Excel/CSV list from the portal (Supplier GSTIN, return period,
                    GSTR-3B status). {formatNumber(tracker.status_uploaded)} status row(s) on file.
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <Button variant="outline" onClick={handleExport}>
                    <Download className="h-4 w-4" /> Export CSV
                  </Button>
                  <Button onClick={() => inputRef.current?.click()} loading={busy}>
                    <ClipboardCheck className="h-4 w-4" /> Upload status file
                  </Button>
                  <input
                    ref={inputRef}
                    type="file"
                    accept=".csv,.xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    className="hidden"
                    onChange={(e) => handle(e.target.files?.[0])}
                  />
                </div>
              </div>
              {uploadError && (
                <div className="px-5 pt-4">
                  <Alert variant="danger" title="Upload failed">
                    {uploadError}
                  </Alert>
                </div>
              )}
              {exportError && (
                <div className="px-5 pt-4">
                  <Alert variant="danger" title="Export failed">
                    {exportError}
                  </Alert>
                </div>
              )}
              <SupplierCards tracker={tracker} />
            </Card>

            <Card>
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-4">
                <div>
                  <h2 className="text-sm font-semibold text-slate-900">Documents</h2>
                  <p className="text-sm text-slate-500">
                    Every books document with its Rule 37A state and deadline.
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {(["all", "reversal_due", "unknown", "safe"] as const).map((key) => (
                    <button
                      key={key}
                      type="button"
                      onClick={() => setFilter(key)}
                      className={cn(
                        "rounded-full px-3 py-1 text-xs font-medium ring-1 ring-inset transition",
                        filter === key
                          ? "bg-slate-800 text-white ring-slate-800"
                          : "bg-white text-slate-600 ring-slate-300 hover:bg-slate-50",
                      )}
                    >
                      {key === "all" ? "All" : STATE_STYLES[key].label}
                    </button>
                  ))}
                </div>
              </div>
              <RowsTable tracker={tracker} filter={filter} />
            </Card>
          </>
        )}
      </div>
    </>
  );
}

function SupplierCards({ tracker }: { tracker: Rule37aTracker }) {
  const [copied, setCopied] = useState<string | null>(null);

  async function copy(text: string, key: string) {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(key);
      setTimeout(() => setCopied(null), 1500);
    } catch {
      /* clipboard blocked; the text is still visible for manual copy */
    }
  }

  const unfiled = tracker.suppliers.filter((s) => s.state === "reversal_due");

  if (unfiled.length === 0) {
    return (
      <EmptyState
        title="No supplier with an unfiled GSTR-3B"
        description="Upload the filing-status list; suppliers whose 3B is missing for any month will appear here with a message."
        icon={CheckCircle2}
      />
    );
  }

  return (
    <ul className="divide-y divide-slate-100">
      {unfiled.map((s) => (
        <li key={s.gstin} className="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-start">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
              <span className="font-medium text-slate-800">{s.name || s.gstin}</span>
              <span className="font-mono text-xs text-slate-400">{s.gstin}</span>
              <span className="text-xs text-slate-400">
                {s.months.map((m) => formatFp(m)).join(", ")} · {formatINR(s.total)}
              </span>
            </div>
            <p className="mt-2 whitespace-pre-wrap rounded-lg bg-rose-50/60 px-3 py-2 text-sm text-slate-700">
              {s.message}
            </p>
          </div>
          <Button variant="outline" size="sm" onClick={() => copy(s.message, s.gstin)} className="shrink-0">
            {copied === s.gstin ? (
              <>
                <CheckCircle2 className="h-4 w-4 text-emerald-600" /> Copied
              </>
            ) : (
              <>
                <Copy className="h-4 w-4" /> Copy message
              </>
            )}
          </Button>
        </li>
      ))}
    </ul>
  );
}

function RowsTable({
  tracker,
  filter,
}: {
  tracker: Rule37aTracker;
  filter: "all" | Rule37aState;
}) {
  const rows = tracker.rows.filter((r) => filter === "all" || r.state === filter);
  if (rows.length === 0) {
    return (
      <EmptyState
        title="No documents in this filter"
        description="Upload the purchase register for each return period, then the supplier filing-status list."
        icon={ClipboardCheck}
      />
    );
  }
  return (
    <>
      <div className="divide-y divide-slate-100 md:hidden">
        {rows.map((r, index) => {
          const style = STATE_STYLES[r.state];
          const invoice = r.invoice;
          return (
            <div key={index} className="px-4 py-3">
              <div className="flex items-start justify-between gap-2">
                <span
                  className={cn(
                    "inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset",
                    style.className,
                  )}
                >
                  <style.Icon className="h-3.5 w-3.5" />
                  {style.label}
                </span>
                <span className="shrink-0 text-sm font-medium text-slate-700 tnum">
                  {formatINR(invoice.igst + invoice.cgst + invoice.sgst + invoice.cess)}
                </span>
              </div>
              <p className="mt-1.5 truncate text-sm font-medium text-slate-800">
                {invoice.invoice_number}
              </p>
              <p className="truncate text-xs text-slate-500">
                {invoice.supplier_name || invoice.supplier_gstin} · {formatFp(invoice.period)} ·{" "}
                {formatDate(invoice.invoice_date)}
              </p>
              {r.deadline && (
                <p className="mt-0.5 text-xs text-slate-400">Deadline {formatDate(r.deadline)}</p>
              )}
              <p className="mt-1 text-xs text-slate-500">{r.reason}</p>
            </div>
          );
        })}
      </div>
      <div className="hidden md:block">
        <Table>
          <Thead>
            <Tr>
              <Th>State</Th>
              <Th>Supplier</Th>
              <Th>Document</Th>
              <Th>Period</Th>
              <Th className="text-right">Tax</Th>
              <Th>Deadline</Th>
              <Th>Reason</Th>
            </Tr>
          </Thead>
          <Tbody>
            {rows.map((r, index) => {
              const style = STATE_STYLES[r.state];
              const invoice = r.invoice;
              return (
                <Tr key={index}>
                  <Td>
                    <span
                      className={cn(
                        "inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset",
                        style.className,
                      )}
                    >
                      <style.Icon className="h-3.5 w-3.5" />
                      {style.label}
                    </span>
                  </Td>
                  <Td>
                    <p className="max-w-[160px] truncate text-slate-700">
                      {invoice.supplier_name || "—"}
                    </p>
                    <p className="font-mono text-xs text-slate-400">{invoice.supplier_gstin}</p>
                  </Td>
                  <Td>
                    <p className="max-w-[160px] truncate font-medium text-slate-800">
                      {invoice.invoice_number}
                    </p>
                    <p className="text-xs text-slate-400">{formatDate(invoice.invoice_date)}</p>
                  </Td>
                  <Td className="text-slate-600">{formatFp(invoice.period)}</Td>
                  <Td className="text-right tnum">{formatINR(invoice.igst + invoice.cgst + invoice.sgst + invoice.cess)}</Td>
                  <Td className="text-slate-600">{r.deadline ? formatDate(r.deadline) : "—"}</Td>
                  <Td className="max-w-md text-sm text-slate-500">{r.reason}</Td>
                </Tr>
              );
            })}
          </Tbody>
        </Table>
      </div>
    </>
  );
}
