import { Play } from "lucide-react";
import { useRunMatch, useSummary } from "@/features/workspace/hooks";
import { formatDateTime, formatINR, formatNumber } from "@/core/format";
import { Card } from "@/shared/ui/card";
import { Button } from "@/shared/ui/button";
import { EmptyState } from "@/shared/ui/feedback";
import { Stat } from "@/shared/ui/stat";
import { UploadsCard } from "./UploadsCard";

export function OverviewTab({ periodId }: { periodId: string }) {
  const { data: summary } = useSummary(periodId);
  const runMatch = useRunMatch();

  const hasFiles = summary ? summary.invoices["2B"] + summary.invoices.books > 0 : false;
  const hasBoth = summary ? summary.invoices["2B"] > 0 && summary.invoices.books > 0 : false;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="2B documents" value={formatNumber(summary?.invoices["2B"])} tone="brand" />
        <Stat label="Books rows" value={formatNumber(summary?.invoices.books)} tone="brand" />
        <Stat
          label="ITC supported by 2B"
          value={formatINR(summary?.invoices.safe_amount)}
          tone="success"
        />
        <Stat
          label="Open items"
          value={formatNumber(summary?.items.open)}
          tone={summary && summary.items.open > 0 ? "warning" : "success"}
          hint={`${formatNumber(summary?.items.total)} total in latest run`}
        />
      </div>

      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-4">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">Source files</h2>
            <p className="text-sm text-slate-500">
              Upload the GSTR-2B JSON, the purchase register and the IMS download for this period.
            </p>
          </div>
          <div className="flex items-center gap-2">
            {hasFiles && (
              <span className="text-xs text-slate-400">
                {hasBoth ? "Ready to match" : "Upload both sources to match"}
              </span>
            )}
            <Button
              onClick={() => runMatch.mutate(periodId)}
              loading={runMatch.isPending}
              disabled={!hasBoth}
              title={hasBoth ? "Run the deterministic matcher" : "Upload both 2B and books first"}
            >
              <Play className="h-4 w-4" /> Run matcher
            </Button>
          </div>
        </div>
        <div className="px-5 py-4">
          <UploadsCard periodId={periodId} />
        </div>
      </Card>

      <Card>
        <div className="border-b border-slate-100 px-5 py-4">
          <h2 className="text-sm font-semibold text-slate-900">Match runs</h2>
          <p className="text-sm text-slate-500">
            The queue shows the latest run. Older runs are kept for audit.
          </p>
        </div>
        {!summary?.last_run && (
          <EmptyState
            title="No runs yet"
            description="Run the matcher to produce match decisions and the mismatch queue."
            icon={Play}
          />
        )}
        {summary?.last_run && (
          <div className="grid grid-cols-2 gap-4 px-5 py-4 sm:grid-cols-4">
            <RunStat label="Documents" value={formatNumber(summary.last_run.document_count)} />
            <RunStat label="Decisions" value={formatNumber(summary.last_run.decisions)} />
            <RunStat label="Low confidence" value={formatNumber(summary.last_run.review_queue)} />
            <RunStat label="Mismatch items" value={formatNumber(summary.last_run.items)} />
            <div className="sm:col-span-4 text-xs text-slate-400">
              Last run {formatDateTime(summary.last_run.created_at)} · {summary.runs.length} run(s) total
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}

function RunStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-slate-50 px-4 py-3">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-1 text-lg font-semibold text-slate-900 tnum">{value}</p>
    </div>
  );
}
