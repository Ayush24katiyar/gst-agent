import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ChevronRight, Download } from "lucide-react";
import { api } from "@/lib/api";
import { usePairs, usePeriod, useSummary } from "@/lib/hooks";
import { formatFp } from "@/lib/format";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState, Skeleton } from "@/components/ui/feedback";
import { Tabs } from "@/components/ui/tabs";
import { OverviewTab } from "@/components/period/OverviewTab";
import { QueueTab } from "@/components/period/QueueTab";
import { PairsTab } from "@/components/period/PairsTab";
import { ImsTab } from "@/components/period/ImsTab";
import { PreFilingTab } from "@/components/period/PreFilingTab";

export function PeriodPage() {
  const { periodId = "" } = useParams();
  const { data: period, isLoading, error } = usePeriod(periodId);
  const { data: summary } = useSummary(periodId);
  const { data: pairs } = usePairs(periodId);
  const [tab, setTab] = useState("queue");

  if (isLoading) {
    return (
      <div className="px-8 py-6">
        <Skeleton className="h-8 w-64" />
      </div>
    );
  }

  if (error || !period) {
    return (
      <>
        <PageHeader title="Period" />
        <div className="px-8 py-6">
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
          <a href={api.exportUrl(periodId)} download>
            <Button variant="outline">
              <Download className="h-4 w-4" /> Export CSV
            </Button>
          </a>
        }
      />

      <div className="px-8 pt-6">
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

      <div className="px-8 py-6">
        {tab === "queue" && <QueueTab periodId={periodId} />}
        {tab === "pairs" && <PairsTab periodId={periodId} />}
        {tab === "ims" && <ImsTab periodId={periodId} onGoToFiles={() => setTab("overview")} />}
        {tab === "overview" && <OverviewTab periodId={periodId} />}
        {tab === "prefiling" && <PreFilingTab periodId={periodId} />}
      </div>
    </>
  );
}
