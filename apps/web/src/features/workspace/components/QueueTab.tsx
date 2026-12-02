import { useMemo, useState } from "react";
import { ChevronRight, ListChecks } from "lucide-react";
import { useItems, useSummary } from "@/features/workspace/hooks";
import { formatINR, formatDate } from "@/core/format";
import { cn } from "@/core/utils";
import type { Item } from "@/core/types";
import { BucketBadge, StatusBadge, itemAmount, itemDocumentLabel, itemSupplierLabel } from "@/core/labels";
import { EmptyState, Skeleton } from "@/shared/ui/feedback";
import { Input, Select } from "@/shared/ui/form";
import { Tbody, Td, Th, Thead, Tr, Table } from "@/shared/ui/table";
import { ItemDrawer } from "./ItemDrawer";

const bucketFilters = [
  { value: "", label: "All buckets" },
  { value: "2b_only", label: "2B only" },
  { value: "books_only", label: "Books only" },
  { value: "matched_with_differences", label: "Matched with differences" },
];

const statusFilters = [
  { value: "", label: "All statuses" },
  { value: "open", label: "Open" },
  { value: "chased", label: "Chased" },
  { value: "resolved", label: "Resolved" },
  { value: "accepted", label: "Accepted" },
  { value: "closed", label: "Closed" },
];

export function QueueTab({ periodId }: { periodId: string }) {
  const { data: items, isLoading } = useItems(periodId);
  const { data: summary } = useSummary(periodId);
  const [bucket, setBucket] = useState("");
  const [status, setStatus] = useState("");
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<string | null>(null);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (items ?? []).filter((item) => {
      if (bucket && item.bucket !== bucket) return false;
      if (status && item.status !== status) return false;
      if (!q) return true;
      const haystack = [
        itemDocumentLabel(item),
        itemSupplierLabel(item),
        item.two_b?.invoice_number,
        item.books.map((b) => b.invoice_number).join(" "),
        item.owner ?? "",
      ]
        .join(" ")
        .toLowerCase();
      return haystack.includes(q);
    });
  }, [items, bucket, status, query]);

  const counts = summary?.items.by_bucket ?? {};

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-end">
        <div className="w-full sm:w-56">
          <label className="label">Search</label>
          <Input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Invoice no, supplier, owner"
          />
        </div>
        <div className="w-full sm:w-52">
          <label className="label">Bucket</label>
          <Select value={bucket} onChange={(e) => setBucket(e.target.value)}>
            {bucketFilters.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </Select>
        </div>
        <div className="w-full sm:w-44">
          <label className="label">Status</label>
          <Select value={status} onChange={(e) => setStatus(e.target.value)}>
            {statusFilters.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </Select>
        </div>
        <div className="flex flex-wrap gap-2 sm:ml-auto">
          {Object.entries(counts).map(([b, count]) => (
            <button
              key={b}
              onClick={() => setBucket(bucket === b ? "" : b)}
              className={cn(
                "flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs transition",
                bucket === b
                  ? "border-brand-500 bg-brand-50"
                  : "border-slate-200 bg-white hover:border-slate-300",
              )}
            >
              <BucketBadge bucket={b} />
              <span className="tnum text-slate-500">{count}</span>
            </button>
          ))}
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
        {items && items.length === 0 && (
          <EmptyState
            icon={ListChecks}
            title="No mismatch items"
            description={
              summary && summary.invoices["2B"] + summary.invoices.books > 0
                ? "Run the matcher to compare 2B against the purchase register."
                : "Upload a GSTR-2B file and a purchase register, then run the matcher."
            }
          />
        )}
        {items && items.length > 0 && filtered.length === 0 && (
          <EmptyState title="Nothing matches these filters" description="Clear the search or filters." />
        )}
        {items && filtered.length > 0 && (
          <>
            <div className="divide-y divide-slate-100 md:hidden">
              {filtered.map((item) => (
                <MobileQueueRow key={item.id} item={item} onOpen={() => setSelected(item.id)} />
              ))}
            </div>
            <div className="hidden md:block">
              <Table>
                <Thead>
                  <Tr>
                    <Th>Bucket</Th>
                    <Th>Document</Th>
                    <Th>Supplier</Th>
                    <Th className="text-right">Amount</Th>
                    <Th>Status</Th>
                    <Th>Owner</Th>
                    <Th>Due</Th>
                    <Th className="w-10" />
                  </Tr>
                </Thead>
                <Tbody>
                  {filtered.map((item) => (
                    <QueueRow key={item.id} item={item} onOpen={() => setSelected(item.id)} />
                  ))}
                </Tbody>
              </Table>
            </div>
          </>
        )}
      </div>

      <ItemDrawer itemId={selected} periodId={periodId} onClose={() => setSelected(null)} />
    </div>
  );
}

function QueueRow({ item, onOpen }: { item: Item; onOpen: () => void }) {
  const amount = itemAmount(item);
  return (
    <Tr onClick={onOpen} className="cursor-pointer">
      <Td>
        <BucketBadge bucket={item.bucket} />
      </Td>
      <Td className="font-medium text-slate-800">{itemDocumentLabel(item)}</Td>
      <Td className="text-slate-500">{itemSupplierLabel(item)}</Td>
      <Td className="text-right tnum">{formatINR(amount)}</Td>
      <Td>
        <StatusBadge status={item.status} />
      </Td>
      <Td className="text-slate-600">{item.owner || <span className="text-slate-300">—</span>}</Td>
      <Td className="text-slate-600">{formatDate(item.due_date)}</Td>
      <Td>
        <ChevronRight className="h-4 w-4 text-slate-300" />
      </Td>
    </Tr>
  );
}

function MobileQueueRow({ item, onOpen }: { item: Item; onOpen: () => void }) {
  return (
    <button
      type="button"
      onClick={onOpen}
      className="block w-full px-4 py-3 text-left transition active:bg-slate-50"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="truncate font-medium text-slate-800">{itemDocumentLabel(item)}</p>
          <p className="truncate text-xs text-slate-500">{itemSupplierLabel(item)}</p>
        </div>
        <span className="shrink-0 text-sm font-medium text-slate-700 tnum">
          {formatINR(itemAmount(item))}
        </span>
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-1.5">
        <BucketBadge bucket={item.bucket} />
        <StatusBadge status={item.status} />
        {item.owner && <span className="text-xs text-slate-500">{item.owner}</span>}
        {item.due_date && (
          <span className="text-xs text-slate-400">due {formatDate(item.due_date)}</span>
        )}
        <ChevronRight className="ml-auto h-4 w-4 text-slate-300" />
      </div>
    </button>
  );
}
