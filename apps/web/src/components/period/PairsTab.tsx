import { Fragment, useMemo, useState } from "react";
import { usePairs } from "@/lib/hooks";
import { formatINR, formatScore } from "@/lib/format";
import { BucketBadge, ConfidenceBadge } from "@/lib/labels";
import { EmptyState, Skeleton } from "@/components/ui/feedback";
import { Select } from "@/components/ui/form";
import { Tbody, Td, Th, Thead, Tr, Table } from "@/components/ui/table";
import { InvoiceCompare } from "./InvoiceCompare";

const filters = [
  { value: "", label: "All pairs" },
  { value: "matched", label: "Matched" },
  { value: "matched_with_differences", label: "Matched with differences" },
];

export function PairsTab({ periodId }: { periodId: string }) {
  const { data: pairs, isLoading } = usePairs(periodId);
  const [bucket, setBucket] = useState("");
  const [openId, setOpenId] = useState<string | null>(null);

  const filtered = useMemo(
    () => (pairs ?? []).filter((p) => !bucket || p.bucket === bucket),
    [pairs, bucket],
  );

  return (
    <div className="space-y-4">
      <div className="flex items-end gap-3">
        <div className="w-64">
          <label className="label">Bucket</label>
          <Select value={bucket} onChange={(e) => setBucket(e.target.value)}>
            {filters.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </Select>
        </div>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        {isLoading && (
          <div className="space-y-3 p-5">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-9 w-full" />
            ))}
          </div>
        )}
        {pairs && pairs.length === 0 && (
          <EmptyState title="No match decisions yet" description="Run the matcher to see every pair and its reason." />
        )}
        {pairs && filtered.length > 0 && (
          <Table>
            <Thead>
              <Tr>
                <Th>Bucket</Th>
                <Th>Tier</Th>
                <Th className="text-right">Score</Th>
                <Th>Confidence</Th>
                <Th>2B document</Th>
                <Th>Books document(s)</Th>
                <Th>Reason codes</Th>
                <Th className="w-10" />
              </Tr>
            </Thead>
            <Tbody>
              {filtered.map((p) => (
                <Fragment key={p.id}>
                  <Tr onClick={() => setOpenId(openId === p.id ? null : p.id)} className="cursor-pointer">
                    <Td>
                      <BucketBadge bucket={p.bucket} />
                    </Td>
                    <Td className="tnum">{p.tier}</Td>
                    <Td className="text-right tnum">{formatScore(p.score)}</Td>
                    <Td>
                      <ConfidenceBadge confidence={p.confidence} />
                    </Td>
                    <Td className="font-medium text-slate-800">
                      {p.two_b?.invoice_number || <span className="text-slate-300">—</span>}
                    </Td>
                    <Td className="text-slate-600">
                      {p.books.length === 0 ? (
                        <span className="text-slate-300">—</span>
                      ) : (
                        p.books.map((b) => b.invoice_number).join(", ")
                      )}
                    </Td>
                    <Td>
                      <div className="flex max-w-xs flex-wrap gap-1">
                        {p.reason_codes.map((c) => (
                          <span key={c} className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-xs text-slate-600">
                            {c}
                          </span>
                        ))}
                      </div>
                    </Td>
                    <Td>{openId === p.id ? "▲" : "▼"}</Td>
                  </Tr>
                  {openId === p.id && (
                    <tr key={`${p.id}-detail`} className="bg-slate-50/60">
                      <td colSpan={8} className="px-4 py-4">
                        <p className="mb-3 text-sm text-slate-600">{p.reason}</p>
                        <InvoiceCompare twoB={p.two_b} books={p.books} />
                        {p.two_b && (
                          <p className="mt-2 text-right text-sm text-slate-500">
                            2B total{" "}
                            <span className="font-medium text-slate-800 tnum">
                              {formatINR(
                                p.two_b.taxable_value +
                                  p.two_b.igst +
                                  p.two_b.cgst +
                                  p.two_b.sgst +
                                  p.two_b.cess,
                              )}
                            </span>
                          </p>
                        )}
                      </td>
                    </tr>
                  )}
                </Fragment>
              ))}
            </Tbody>
          </Table>
        )}
      </div>
    </div>
  );
}
