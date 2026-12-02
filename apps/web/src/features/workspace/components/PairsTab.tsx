import { Fragment, useMemo, useState } from "react";
import { ChevronDown, ChevronUp } from "lucide-react";
import { usePairs } from "@/features/workspace/hooks";
import { formatINR, formatScore } from "@/core/format";
import { BucketBadge, ConfidenceBadge } from "@/core/labels";
import { EmptyState, Skeleton } from "@/shared/ui/feedback";
import { Select } from "@/shared/ui/form";
import { Tbody, Td, Th, Thead, Tr, Table } from "@/shared/ui/table";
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
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
        <div className="w-full sm:w-64">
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
          <>
            <div className="divide-y divide-slate-100 md:hidden">
              {filtered.map((p) => {
                const expanded = openId === p.id;
                return (
                  <div key={p.id}>
                    <button
                      type="button"
                      onClick={() => setOpenId(expanded ? null : p.id)}
                      className="block w-full px-4 py-3 text-left transition active:bg-slate-50"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <BucketBadge bucket={p.bucket} />
                          <ConfidenceBadge confidence={p.confidence} />
                          <span className="text-xs text-slate-400 tnum">
                            tier {p.tier} · {formatScore(p.score)}
                          </span>
                        </div>
                        {expanded ? (
                          <ChevronUp className="h-4 w-4 shrink-0 text-slate-400" />
                        ) : (
                          <ChevronDown className="h-4 w-4 shrink-0 text-slate-400" />
                        )}
                      </div>
                      <p className="mt-1.5 truncate text-sm font-medium text-slate-800">
                        {p.two_b?.invoice_number ?? "—"}
                      </p>
                      <p className="truncate text-xs text-slate-500">
                        {p.books.length === 0
                          ? "No books document"
                          : p.books.map((b) => b.invoice_number).join(", ")}
                      </p>
                    </button>
                    {expanded && (
                      <div className="border-t border-slate-100 bg-slate-50/60 px-4 py-3">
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
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            <div className="hidden md:block">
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
            </div>
          </>
        )}
      </div>
    </div>
  );
}
