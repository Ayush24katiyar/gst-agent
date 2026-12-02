import { Link } from "react-router-dom";
import { Building2, CalendarDays, CircleDollarSign, ListChecks } from "lucide-react";
import { useDashboard } from "@/features/dashboard/hooks";
import { formatFp, formatINRCompact, formatNumber } from "@/core/format";
import { cn } from "@/core/utils";
import { PageHeader } from "@/app/PageHeader";
import { Button } from "@/shared/ui/button";
import { Card } from "@/shared/ui/card";
import { EmptyState, Skeleton } from "@/shared/ui/feedback";
import { BucketBadge } from "@/core/labels";
import { Tbody, Td, Th, Thead, Tr, Table } from "@/shared/ui/table";
import { Stat } from "@/shared/ui/stat";

export function DashboardPage() {
  const { data, isLoading, error } = useDashboard();

  return (
    <>
      <PageHeader
        title="Dashboard"
        description="A firm-wide view of every client period and its open reconciliation work."
        actions={
          <Link to="/clients">
            <Button variant="outline">
              <Building2 className="h-4 w-4" /> Clients
            </Button>
          </Link>
        }
      />

      <div className="space-y-6 px-4 py-4 sm:px-8 sm:py-6">
        {isLoading && (
          <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-24" />
            ))}
          </div>
        )}
        {error && (
          <Card>
            <EmptyState title="Could not load the dashboard" description={String(error)} />
          </Card>
        )}

        {data && (
          <>
            <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
              <Stat
                label="Clients"
                value={formatNumber(data.totals.clients)}
                icon={<Building2 className="h-4 w-4" />}
                tone="brand"
              />
              <Stat
                label="Return periods"
                value={formatNumber(data.totals.periods)}
                icon={<CalendarDays className="h-4 w-4" />}
                tone="brand"
              />
              <Stat
                label="Open items"
                value={formatNumber(data.totals.open_items)}
                icon={<ListChecks className="h-4 w-4" />}
                tone={data.totals.open_items > 0 ? "warning" : "success"}
                hint="Across all periods"
              />
              <Stat
                label="ITC supported by 2B"
                value={formatINRCompact(data.totals.safe_amount)}
                icon={<CircleDollarSign className="h-4 w-4" />}
                tone="success"
                hint="Sum of available 2B tax"
              />
            </div>

            <Card>
              <div className="border-b border-slate-100 px-4 py-4 sm:px-5">
                <h2 className="text-sm font-semibold text-slate-900">Client periods</h2>
                <p className="text-sm text-slate-500">
                  Open a period to upload files, run the matcher and work the mismatch queue.
                </p>
              </div>
              {data.periods.length === 0 ? (
                <EmptyState
                  title="No periods yet"
                  description="Create a client, add a GSTIN and a return period to get started."
                  icon={CalendarDays}
                  action={
                    <Link to="/clients">
                      <Button>Go to clients</Button>
                    </Link>
                  }
                />
              ) : (
                <>
                  <div className="divide-y divide-slate-100 md:hidden">
                    {data.periods.map((p) => (
                      <Link
                        key={p.id}
                        to={`/periods/${p.id}`}
                        className="block px-4 py-3 transition active:bg-slate-50"
                      >
                        <div className="flex items-start justify-between gap-3">
                          <div className="min-w-0">
                            <p className="truncate font-medium text-slate-900">{p.client_name}</p>
                            <p className="mt-0.5 truncate font-mono text-xs text-slate-400">
                              {p.gstin} · {formatFp(p.fp)}
                            </p>
                          </div>
                          <span className="shrink-0 text-sm font-medium text-slate-700 tnum">
                            {formatINRCompact(p.safe_amount)}
                          </span>
                        </div>
                        <div className="mt-2 flex flex-wrap items-center gap-1.5">
                          <span className="text-xs text-slate-500">
                            2B {formatNumber(p.invoices["2B"])} / Books {formatNumber(p.invoices.books)}
                          </span>
                          <span
                            className={cn(
                              "rounded-md px-1.5 py-0.5 text-xs font-medium",
                              p.items.open > 0
                                ? "bg-amber-50 text-amber-700"
                                : "bg-emerald-50 text-emerald-700",
                            )}
                          >
                            {formatNumber(p.items.open)} open
                          </span>
                          {Object.entries(p.items.by_bucket).map(([bucket, count]) => (
                            <span key={bucket} className="inline-flex items-center gap-1">
                              <BucketBadge bucket={bucket} />
                              <span className="text-[11px] text-slate-400 tnum">{count}</span>
                            </span>
                          ))}
                        </div>
                      </Link>
                    ))}
                  </div>

                  <div className="hidden md:block">
                    <Table>
                      <Thead>
                        <Tr>
                          <Th>Client</Th>
                          <Th>GSTIN</Th>
                          <Th>Period</Th>
                          <Th className="text-right">2B / Books</Th>
                          <Th className="text-right">Open items</Th>
                          <Th>Buckets</Th>
                          <Th className="text-right">Safe ITC</Th>
                          <Th className="w-28" />
                        </Tr>
                      </Thead>
                      <Tbody>
                        {data.periods.map((p) => (
                          <Tr key={p.id}>
                            <Td className="font-medium text-slate-900">{p.client_name}</Td>
                            <Td className="font-mono text-xs text-slate-500">{p.gstin}</Td>
                            <Td>{formatFp(p.fp)}</Td>
                            <Td className="text-right tnum">
                              {formatNumber(p.invoices["2B"])} / {formatNumber(p.invoices.books)}
                            </Td>
                            <Td className="text-right tnum">
                              <span
                                className={
                                  p.items.open > 0 ? "font-semibold text-amber-700" : "text-slate-500"
                                }
                              >
                                {formatNumber(p.items.open)}
                              </span>
                              <span className="text-slate-400"> / {formatNumber(p.items.total)}</span>
                            </Td>
                            <Td>
                              <div className="flex flex-wrap gap-1">
                                {Object.entries(p.items.by_bucket).map(([bucket, count]) => (
                                  <span key={bucket} className="inline-flex items-center gap-1">
                                    <BucketBadge bucket={bucket} />
                                    <span className="text-xs text-slate-400 tnum">{count}</span>
                                  </span>
                                ))}
                              </div>
                            </Td>
                            <Td className="text-right tnum">{formatINRCompact(p.safe_amount)}</Td>
                            <Td className="text-right">
                              <Link to={`/periods/${p.id}`}>
                                <Button variant="outline" size="sm">
                                  Open
                                </Button>
                              </Link>
                            </Td>
                          </Tr>
                        ))}
                      </Tbody>
                    </Table>
                  </div>
                </>
              )}
            </Card>
          </>
        )}
      </div>
    </>
  );
}
