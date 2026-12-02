import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ChevronRight, Download } from "lucide-react";
import { exportItemsCsv } from "@/core/export";
import { usePairs, usePeriod, useSummary } from "@/features/workspace/hooks";
import { formatFp } from "@/core/format";
import { PageHeader } from "@/app/PageHeader";
import { Button } from "@/shared/ui/button";
import { Card } from "@/shared/ui/card";
import { EmptyState, Skeleton } from "@/shared/ui/feedback";
import { Tabs } from "@/shared/ui/tabs";
import { OverviewTab } from "@/features/workspace/components/OverviewTab";
import { QueueTab } from "@/features/workspace/components/QueueTab";
import { PairsTab } from "@/features/workspace/components/PairsTab";
import { ImsTab } from "@/features/workspace/components/ImsTab";
import { PreFilingTab } from "@/features/workspace/components/PreFilingTab";

export function PeriodPage() {
  const { periodId = "" } = useParams();
  const { data: period, isLoading, error } = usePeriod(periodId);
  const { data: summary } = useSummary(periodId);
  const { data: pairs } = usePairs(periodId);
  const [tab, setTab] = useState("queue");
  const [exporting, setExporting] = useState(false);

  async function handleExport() {
    setExporting(true);
    try {
      await exportItemsCsv(periodId);
    } catch (exportError) {
      window.alert(exportError instanceof Error ? exportError.message : String(exportError));
    } finally {
      setExporting(false);
    }
  }

  if (isLoading) {
    return (
      <div className="px-4 py-4 sm:px-8 sm:py-6">
        <Skeleton className="h-8 w-64" />
      </div>
    );
  }

  if (error || !period) {
    return (
      <>
        <PageHeader title="Period" />
        <div className="px-4 py-4 sm:px-8 sm:py-6">
          <Card>
            <EmptyState
              title="Period not found"
              description="It may have been deleted, or the link is wrong."
              action={
                <Link to="/clients">
                  <Button variant="outline">Back to clients</Button>
                </Link>
              }
            />
          </Card>
        </div>
      </>
    );
  }

  const pairsCount = pairs?.length ?? 0;

  return (
    <>
      <PageHeader
        title={period.client_name}
        description={
          <span className="flex flex-wrap items-center gap-1.5">
            <span className="font-mono text-xs">{period.gstin}</span>
            <ChevronRight className="h-3.5 w-3.5 text-slate-300" />
            <span>Return period {formatFp(period.fp)}</span>
          </span>
        }
        actions={
          <Button variant="outline" onClick={handleExport} loading={exporting}>
            <Download className="h-4 w-4" /> Export CSV
          </Button>
        }
      />

      <div className="px-4 pt-4 sm:px-8 sm:pt-6">
        <Tabs
          active={tab}
          onChange={setTab}
          items={[
            { key: "queue", label: "Mismatch queue", count: summary?.last_run?.items ?? 0 },
            { key: "pairs", label: "Match decisions", count: pairsCount },
            { key: "ims", label: "IMS actions" },
            { key: "overview", label: "Files & runs" },
            { key: "prefiling", label: "Pre-filing check" },
          ]}
        />
      </div>

      <div className="px-4 py-4 sm:px-8 sm:py-6">
        {tab === "queue" && <QueueTab periodId={periodId} />}
        {tab === "pairs" && <PairsTab periodId={periodId} />}
        {tab === "ims" && <ImsTab periodId={periodId} onGoToFiles={() => setTab("overview")} />}
        {tab === "overview" && <OverviewTab periodId={periodId} />}
        {tab === "prefiling" && <PreFilingTab periodId={periodId} />}
      </div>
    </>
  );
}
