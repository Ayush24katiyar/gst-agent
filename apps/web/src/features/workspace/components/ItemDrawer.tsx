import { useEffect, useState } from "react";
import { useItem, useItemEvents, useUpdateItem } from "@/features/workspace/hooks";
import { formatDate, formatDateTime, formatScore, toInputDate } from "@/core/format";
import { BucketBadge, StatusBadge } from "@/core/labels";
import { Drawer } from "@/shared/ui/drawer";
import { Button } from "@/shared/ui/button";
import { EmptyState, Skeleton } from "@/shared/ui/feedback";
import { Field, Input, Select, Textarea } from "@/shared/ui/form";
import { InvoiceCompare } from "./InvoiceCompare";

const STATUSES = ["open", "chased", "resolved", "accepted", "closed"];

export function ItemDrawer({
  itemId,
  periodId,
  onClose,
}: {
  itemId: string | null;
  periodId: string;
  onClose: () => void;
}) {
  const { data: item, isLoading } = useItem(itemId);
  const { data: events } = useItemEvents(itemId);
  const updateItem = useUpdateItem(periodId);

  const [owner, setOwner] = useState("");
  const [status, setStatus] = useState("open");
  const [dueDate, setDueDate] = useState("");
  const [notes, setNotes] = useState("");

  useEffect(() => {
    if (item) {
      setOwner(item.owner ?? "");
      setStatus(item.status);
      setDueDate(toInputDate(item.due_date));
      setNotes(item.notes ?? "");
    }
  }, [item]);

  const dirty =
    item &&
    (owner !== (item.owner ?? "") ||
      status !== item.status ||
      dueDate !== toInputDate(item.due_date) ||
      notes !== (item.notes ?? ""));

  async function save() {
    if (!item) return;
    await updateItem.mutateAsync({
      itemId: item.id,
      patch: {
        owner: owner || null,
        status,
        due_date: dueDate || null,
        notes: notes || null,
      },
    });
  }

  return (
    <Drawer
      open={Boolean(itemId)}
      onClose={onClose}
      title={item ? itemDocumentTitle(item) : "Item"}
      subtitle={item ? item.bucket.replace(/_/g, " ") : undefined}
      footer={
        item && (
          <div className="flex items-center justify-between">
            <div className="text-xs text-slate-400">Item {item.id.slice(0, 8)}</div>
            <div className="flex gap-2">
              <Button variant="outline" onClick={onClose}>
                Close
              </Button>
              <Button onClick={save} loading={updateItem.isPending} disabled={!dirty}>
                Save changes
              </Button>
            </div>
          </div>
        )
      }
    >
      {isLoading && <Skeleton className="h-64 w-full" />}
      {item && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center gap-2">
            <BucketBadge bucket={item.bucket} />
            <StatusBadge status={item.status} />
            {item.pair && (
              <span className="text-xs text-slate-400">
                Tier {item.pair.tier} · score {formatScore(item.pair.score)} ·{" "}
                {item.pair.confidence} confidence
              </span>
            )}
          </div>

          {item.pair && (
            <section>
              <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                Why it matched this way
              </h3>
              <div className="rounded-lg border border-slate-200 bg-slate-50 px-4 py-3">
                <div className="flex flex-wrap gap-1.5">
                  {item.pair.reason_codes.map((code) => (
                    <span
                      key={code}
                      className="rounded bg-white px-2 py-0.5 font-mono text-xs text-slate-600 ring-1 ring-slate-200"
                    >
                      {code}
                    </span>
                  ))}
                </div>
                <p className="mt-2 text-sm text-slate-600">{item.pair.reason}</p>
              </div>
            </section>
          )}

          <section>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
              2B vs purchase register
            </h3>
            <InvoiceCompare twoB={item.two_b} books={item.books} />
          </section>

          <section>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
              Resolution
            </h3>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Field label="Owner">
                <Input value={owner} onChange={(e) => setOwner(e.target.value)} placeholder="Who is chasing this" />
              </Field>
              <Field label="Status">
                <Select value={status} onChange={(e) => setStatus(e.target.value)}>
                  {STATUSES.map((s) => (
                    <option key={s} value={s}>
                      {s.replace(/_/g, " ")}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Due date">
                <Input type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
              </Field>
              <Field label="Notes" className="sm:col-span-2">
                <Textarea value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="What was agreed with the supplier / client" />
              </Field>
            </div>
          </section>

          <section>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
              Audit trail
            </h3>
            {events && events.length > 0 ? (
              <ol className="relative space-y-3 border-l border-slate-200 pl-4">
                {events.map((e) => (
                  <li key={e.id} className="relative">
                    <span className="absolute -left-[21px] top-1 h-2.5 w-2.5 rounded-full border-2 border-white bg-brand-500" />
                    <p className="text-sm text-slate-700">
                      <span className="font-medium">{e.actor}</span> {e.action.replace(/_/g, " ")}
                      {Array.isArray(e.detail?.fields) && (
                        <span className="text-slate-500"> — {(e.detail.fields as string[]).join(", ")}</span>
                      )}
                    </p>
                    <p className="text-xs text-slate-400">{formatDateTime(e.created_at)}</p>
                  </li>
                ))}
              </ol>
            ) : (
              <EmptyState title="No events yet" description="Changes to this item are recorded here." />
            )}
          </section>

          {item.due_date && (
            <p className="text-xs text-slate-400">Due {formatDate(item.due_date)}</p>
          )}
        </div>
      )}
    </Drawer>
  );
}

function itemDocumentTitle(item: { two_b: { invoice_number: string } | null; books: { invoice_number: string }[] }): string {
  const ref = item.two_b ?? item.books[0];
  return ref?.invoice_number || "Mismatch item";
}

export function itemDueLabel(item: { due_date: string | null }): string {
  return item.due_date ? formatDate(item.due_date) : "—";
}
