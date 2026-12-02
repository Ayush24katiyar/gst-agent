import { Link } from "react-router-dom";
import { Building2, CalendarDays, CircleDollarSign, ListChecks } from "lucide-react";
import { useDashboard } from "@/lib/hooks";
import { formatFp, formatINRCompact, formatNumber } from "@/lib/format";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState, Skeleton } from "@/components/ui/feedback";
import { BucketBadge } from "@/lib/labels";
import { Tbody, Td, Th, Thead, Tr, Table } from "@/components/ui/table";
import { Stat } from "@/components/ui/stat";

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

      <div className="space-y-6 px-8 py-6">
        {isLoading && (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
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
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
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
              <div className="border-b border-slate-100 px-5 py-4">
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
                          <span className={p.items.open > 0 ? "font-semibold text-amber-700" : "text-slate-500"}>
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
              )}
            </Card>
          </>
        )}
      </div>
    </>
  );
}
