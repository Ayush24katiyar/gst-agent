import { useState } from "react";
import { ShieldCheck } from "lucide-react";
import { useCheckClaim, useClaims, useSummary } from "@/lib/hooks";
import { formatDateTime, formatINR } from "@/lib/format";
import { Alert, EmptyState, Skeleton } from "@/components/ui/feedback";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Field, Input } from "@/components/ui/form";
import { Tbody, Td, Th, Thead, Tr, Table } from "@/components/ui/table";

export function PreFilingTab({ periodId }: { periodId: string }) {
  const { data: summary } = useSummary(periodId);
  const { data: claims, isLoading } = useClaims(periodId);
  const check = useCheckClaim(periodId);
  const [planned, setPlanned] = useState("");
  const [result, setResult] = useState<{ planned: number; safe: number; warning: string } | null>(null);

  const safe = summary?.invoices.safe_amount ?? 0;

  async function run(e: React.FormEvent) {
    e.preventDefault();
    const value = Number(planned);
    if (!Number.isFinite(value) || value < 0) return;
    const res = await check.mutateAsync(value);
    setResult({ planned: res.planned_credit, safe: res.safe_amount, warning: res.warning });
  }

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <Card>
        <div className="border-b border-slate-100 px-5 py-4">
          <h2 className="text-sm font-semibold text-slate-900">Pre-filing credit check</h2>
          <p className="text-sm text-slate-500">
            Compare the credit you plan to claim against what GSTR-2B supports.
          </p>
        </div>
        <div className="space-y-4 px-5 py-4">
          <div className="flex items-center justify-between rounded-lg bg-slate-50 px-4 py-3">
            <span className="text-sm text-slate-600">Supported by 2B</span>
            <span className="text-lg font-semibold text-slate-900 tnum">{formatINR(safe)}</span>
          </div>
          <form onSubmit={run} className="space-y-4">
            <Field label="Planned credit (INR)">
              <Input
                value={planned}
                onChange={(e) => setPlanned(e.target.value.replace(/[^\d.]/g, ""))}
                placeholder="150000"
                inputMode="decimal"
              />
            </Field>
            <Button type="submit" loading={check.isPending} disabled={!planned}>
              <ShieldCheck className="h-4 w-4" /> Check
            </Button>
          </form>
          {result && (
            <Alert variant={result.warning ? "warning" : "success"} title={result.warning ? "Warning" : "Within 2B"}>
              {result.warning ? (
                <>
                  Planned {formatINR(result.planned)} exceeds the {formatINR(result.safe)} supported by
                  GSTR-2B.
                </>
              ) : (
                <>
                  Planned {formatINR(result.planned)} is within the {formatINR(result.safe)} supported by
                  GSTR-2B.
                </>
              )}
            </Alert>
          )}
          <p className="text-xs text-slate-400">
            Provisional formula, marked UNVERIFIED in the domain notes. A CA must verify it before a
            pilot.
          </p>
        </div>
      </Card>

      <Card>
        <div className="border-b border-slate-100 px-5 py-4">
          <h2 className="text-sm font-semibold text-slate-900">Check history</h2>
          <p className="text-sm text-slate-500">Every pre-filing check saved for this period.</p>
        </div>
        {isLoading && <Skeleton className="m-5 h-32" />}
        {claims && claims.length === 0 && (
          <EmptyState title="No checks yet" description="Run a check to record it here." icon={ShieldCheck} />
        )}
        {claims && claims.length > 0 && (
          <Table>
            <Thead>
              <Tr>
                <Th>Planned</Th>
                <Th className="text-right">Safe</Th>
                <Th>Result</Th>
                <Th>When</Th>
              </Tr>
            </Thead>
            <Tbody>
              {claims.map((c) => (
                <Tr key={c.id}>
                  <Td className="tnum">{formatINR(c.planned_credit)}</Td>
                  <Td className="text-right tnum">{formatINR(c.safe_amount)}</Td>
                  <Td>
                    {c.warning ? (
                      <span className="text-amber-700">Exceeds 2B</span>
                    ) : (
                      <span className="text-emerald-700">Within 2B</span>
                    )}
                  </Td>
                  <Td className="text-slate-500">{formatDateTime(c.created_at)}</Td>
                </Tr>
              ))}
            </Tbody>
          </Table>
        )}
      </Card>
    </div>
  );
}
