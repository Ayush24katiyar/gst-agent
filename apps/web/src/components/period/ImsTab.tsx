import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Copy,
  Download,
  XCircle,
} from "lucide-react";
import { api } from "@/lib/api";
import { useImsPlan } from "@/lib/hooks";
import { formatDate, formatINR, formatNumber } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { ImsActionRow, ImsActionType, ImsPlan } from "@/lib/types";
import { Alert, EmptyState, Skeleton } from "@/components/ui/feedback";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Stat } from "@/components/ui/stat";
import { Table, Tbody, Td, Th, Thead, Tr } from "@/components/ui/table";

type Filter = "all" | ImsActionType | "review";

const FILTERS: { key: Filter; label: string }[] = [
  { key: "all", label: "All" },
  { key: "ACCEPT", label: "Accept" },
  { key: "REJECT", label: "Reject" },
  { key: "PENDING", label: "Pending" },
  { key: "review", label: "Needs review" },
];

export function ImsTab({
  periodId,
  onGoToFiles,
}: {
  periodId: string;
  onGoToFiles?: () => void;
}) {
  const { plan, isLoading, isError, error, rerun } = useImsPlan(periodId);
  const [filter, setFilter] = useState<Filter>("all");
  const hasRun = useRef(false);

  useEffect(() => {
    if (hasRun.current) return;
    hasRun.current = true;
    rerun();
  }, [rerun]);

  if (isLoading) {
    return <Skeleton className="h-64" />;
  }

  if (isError) {
    const noUpload = error instanceof Error && error.message.includes("Upload the IMS download");
    return (
      <Card>
        <EmptyState
          title="No IMS download yet"
          description="Upload the IMS download (Excel/CSV/JSON from the portal's IMS dashboard) in Files & runs, then return here to see suggested Accept/Reject/Pending actions."
          icon={ClipboardCheck}
          action={
            noUpload && onGoToFiles ? (
              <Button variant="outline" onClick={onGoToFiles}>
                Go to Files & runs
              </Button>
            ) : undefined
          }
        />
      </Card>
    );
  }

  if (!plan) {
    return <Skeleton className="h-64" />;
  }

  const summary = plan.summary;
  const rows = plan.actions.filter((a) => {
    if (filter === "all") return true;
    if (filter === "review") return a.needs_review;
    return a.action === filter;
  });

  return (
    <div className="space-y-6">
      <Alert title={`${summary.actions.needs_review} record(s) need your review`} className="!border-brand-200 !bg-brand-50 !text-brand-900">
        {summary.action_window_note}
      </Alert>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat
          label="Safe ITC (suggested accept)"
          value={formatINR(summary.safe_itc)}
          hint={`${formatNumber(summary.actions.accept)} record(s)`}
          tone="success"
          icon={<CheckCircle2 className="h-4 w-4" />}
        />
        <Stat
          label="Pending ITC"
          value={formatINR(summary.pending_itc)}
          hint={`${formatNumber(summary.actions.pending)} record(s)`}
          tone="warning"
          icon={<Clock className="h-4 w-4" />}
        />
        <Stat
          label="Rejected ITC"
          value={formatINR(summary.rejected_itc)}
          hint={`${formatNumber(summary.actions.reject)} record(s)`}
          tone="danger"
          icon={<XCircle className="h-4 w-4" />}
        />
        <Stat
          label="Vendor follow-ups"
          value={formatNumber(summary.follow_ups)}
          hint="In books, not in IMS"
          tone="default"
          icon={<AlertTriangle className="h-4 w-4" />}
        />
      </div>

      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-4">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">Suggested IMS actions</h2>
            <p className="text-sm text-slate-500">
              One suggestion per IMS record, from the deterministic matcher. Review, then act on the
              portal before the 14th.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <a href={api.imsExportUrl(periodId, "csv")} download>
              <Button variant="outline">
                <Download className="h-4 w-4" /> Action sheet (CSV)
              </Button>
            </a>
            <a href={api.imsExportUrl(periodId, "json")} download>
              <Button variant="outline">
                <Download className="h-4 w-4" /> Offline-tool JSON
              </Button>
            </a>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 px-5 pt-4">
          {FILTERS.map((f) => (
            <button
              key={f.key}
              type="button"
              onClick={() => setFilter(f.key)}
              className={cn(
                "rounded-full px-3 py-1 text-xs font-medium ring-1 ring-inset transition",
                filter === f.key
                  ? "bg-slate-800 text-white ring-slate-800"
                  : "bg-white text-slate-600 ring-slate-300 hover:bg-slate-50",
              )}
            >
              {f.label}
            </button>
          ))}
        </div>

        {rows.length === 0 ? (
          <EmptyState
            title="Nothing in this filter"
            description="Every record has a suggested action; choose another filter to see more."
            icon={ClipboardCheck}
          />
        ) : (
          <Table>
            <Thead>
              <Tr>
                <Th>Suggest</Th>
                <Th>Portal</Th>
                <Th>Supplier</Th>
                <Th>Document</Th>
                <Th>Date</Th>
                <Th className="text-right">Amount</Th>
                <Th>Reason</Th>
              </Tr>
            </Thead>
            <Tbody>
              {rows.map((a) => (
                <ActionRowLine key={a.ims_row} action={a} />
              ))}
            </Tbody>
          </Table>
        )}
      </Card>

      <FollowUpsCard followUps={plan.follow_ups} />
    </div>
  );
}

const ACTION_STYLES: Record<
  ImsActionType,
  { label: string; className: string; Icon: React.ComponentType<{ className?: string }> }
> = {
  ACCEPT: {
    label: "Accept",
    className: "bg-emerald-50 text-emerald-700 ring-emerald-200",
    Icon: CheckCircle2,
  },
  REJECT: {
    label: "Reject",
    className: "bg-rose-50 text-rose-700 ring-rose-200",
    Icon: XCircle,
  },
  PENDING: {
    label: "Pending",
    className: "bg-amber-50 text-amber-800 ring-amber-200",
    Icon: Clock,
  },
};

function ActionRowLine({ action }: { action: ImsActionRow }) {
  const style = ACTION_STYLES[action.action];
  const doc = action.ims;
  const amount = doc.taxable_value + doc.igst + doc.cgst + doc.sgst + doc.cess;
  return (
    <Tr>
      <Td>
        <span
          className={cn(
            "inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset",
            style.className,
          )}
        >
          <style.Icon className="h-3.5 w-3.5" />
          {style.label}
          {action.changed && (
            <span className="rounded bg-white/70 px-1 text-[10px] font-semibold uppercase">new</span>
          )}
        </span>
      </Td>
      <Td>
        <span className="text-xs capitalize text-slate-500">
          {action.existing_action ? portalLabel(action.existing_action) : "No action"}
        </span>
      </Td>
      <Td>
        <p className="max-w-[160px] truncate text-slate-700">{doc.supplier_name || "—"}</p>
        <p className="font-mono text-xs text-slate-400">{doc.supplier_gstin || "—"}</p>
      </Td>
      <Td>
        <p className="max-w-[160px] truncate font-medium text-slate-800">{doc.invoice_number}</p>
        <p className="text-xs capitalize text-slate-400">{doc.document_type}</p>
      </Td>
      <Td className="text-slate-600">{formatDate(doc.invoice_date)}</Td>
      <Td className="text-right tnum">{formatINR(amount)}</Td>
      <Td className="max-w-md">
        <div className="flex items-start gap-2">
          {action.needs_review && (
            <span
              className="inline-flex shrink-0 items-center gap-1 rounded-md bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-800 ring-1 ring-inset ring-amber-200"
              title="A CA should review this record"
            >
              <AlertTriangle className="h-3.5 w-3.5" /> Review
            </span>
          )}
          <span className="text-sm text-slate-500">{action.reason}</span>
        </div>
      </Td>
    </Tr>
  );
}

function portalLabel(action: string): string {
  return { A: "Accepted", R: "Rejected", P: "Pending" }[action] ?? action;
}

function FollowUpsCard({ followUps }: { followUps: ImsPlan["follow_ups"] }) {
  const [copied, setCopied] = useState<number | null>(null);

  async function copy(text: string, row: number) {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(row);
      setTimeout(() => setCopied(null), 1500);
    } catch {
      /* clipboard blocked; the text is still visible for manual copy */
    }
  }

  return (
    <Card>
      <div className="border-b border-slate-100 px-5 py-4">
        <h2 className="text-sm font-semibold text-slate-900">Vendor follow-ups</h2>
        <p className="text-sm text-slate-500">
          In the books but absent from IMS — the supplier probably has not filed GSTR-1/IFF. Send a
          message so they file before the 14th.
        </p>
      </div>
      {followUps.length === 0 ? (
        <EmptyState
          title="No follow-ups"
          description="Every books row has an IMS counterpart. Nothing to chase this month."
          icon={CheckCircle2}
        />
      ) : (
        <ul className="divide-y divide-slate-100">
          {followUps.map((f) => {
            const doc = f.books;
            const amount = doc.taxable_value + doc.igst + doc.cgst + doc.sgst + doc.cess;
            return (
              <li key={f.books_row} className="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-start">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                    <span className="font-medium text-slate-800">{doc.supplier_name || doc.supplier_gstin || "—"}</span>
                    <span className="font-mono text-xs text-slate-400">{doc.supplier_gstin}</span>
                    <span className="text-xs text-slate-400">
                      {doc.invoice_number} · {formatDate(doc.invoice_date)} · {formatINR(amount)}
                    </span>
                  </div>
                  <p className="mt-2 whitespace-pre-wrap rounded-lg bg-slate-50 px-3 py-2 text-sm text-slate-600">
                    {f.message}
                  </p>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => copy(f.message, f.books_row)}
                  className="shrink-0"
                >
                  {copied === f.books_row ? (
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
            );
          })}
        </ul>
      )}
    </Card>
  );
}
