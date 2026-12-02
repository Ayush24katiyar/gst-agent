import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Building2, ShieldAlert } from "lucide-react";
import { useAddGstin, useAddPeriod, useClientGstins, useClients } from "@/features/clients/hooks";
import { formatFp } from "@/core/format";
import { PageHeader } from "@/app/PageHeader";
import { Button } from "@/shared/ui/button";
import { Card } from "@/shared/ui/card";
import { EmptyState, Skeleton } from "@/shared/ui/feedback";
import { Field, Input } from "@/shared/ui/form";
import { Badge } from "@/shared/ui/badge";

export function ClientDetailPage() {
  const { clientId = "" } = useParams();
  const { data: clients } = useClients();
  const client = clients?.find((c) => c.id === clientId);
  const { data: gstins, isLoading, error } = useClientGstins(clientId);

  return (
    <>
      <PageHeader
        title={client?.name ?? "Client"}
        description="GSTINs and their return periods."
        actions={
          <Link to="/clients">
            <Button variant="outline">
              <ArrowLeft className="h-4 w-4" /> All clients
            </Button>
          </Link>
        }
      />

      <div className="space-y-6 px-4 py-4 sm:px-8 sm:py-6">
        <Card>
          <div className="flex flex-wrap items-end justify-between gap-3 px-5 py-4">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">Add GSTIN</h2>
              <p className="text-sm text-slate-500">A client can have several GSTINs.</p>
            </div>
            <AddGstinForm clientId={clientId} />
          </div>
        </Card>

        {isLoading && (
          <div className="space-y-3">
            <Skeleton className="h-24 w-full" />
            <Skeleton className="h-24 w-full" />
          </div>
        )}
        {error && (
          <EmptyState title="Could not load GSTINs" description={String(error)} icon={Building2} />
        )}
        {gstins && gstins.length === 0 && (
          <Card>
            <EmptyState
              title="No GSTINs yet"
              description="Add the client's GSTIN above, then create a return period for it."
              icon={Building2}
            />
          </Card>
        )}
        {gstins?.map((g) => (
          <Card key={g.id}>
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-4">
              <div>
                <p className="text-xs font-medium uppercase tracking-wide text-slate-500">GSTIN</p>
                <p className="mt-0.5 font-mono text-sm font-semibold text-slate-900">{g.gstin}</p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Link to={`/gstins/${g.id}/rule37a`}>
                  <Button variant="outline" size="sm">
                    <ShieldAlert className="h-4 w-4" /> Rule 37A tracker
                  </Button>
                </Link>
                <AddPeriodForm gstinId={g.id} />
              </div>
            </div>
            {g.periods.length === 0 ? (
              <EmptyState
                title="No periods"
                description="Create a return period (MMYYYY) to upload 2B and the purchase register."
              />
            ) : (
              <table className="w-full text-sm">
                <tbody className="divide-y divide-slate-100">
                  {g.periods.map((p) => (
                    <tr key={p.id} className="hover:bg-slate-50/70">
                      <td className="px-5 py-3">
                        <Badge variant="brand">Return period</Badge>
                      </td>
                      <td className="px-5 py-3 font-medium text-slate-800">{formatFp(p.fp)}</td>
                      <td className="px-5 py-3 text-right">
                        <Link to={`/periods/${p.id}`}>
                          <Button variant="outline" size="sm">
                            Open workspace
                          </Button>
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>
        ))}
      </div>
    </>
  );
}

function AddGstinForm({ clientId }: { clientId: string }) {
  const [value, setValue] = useState("");
  const addGstin = useAddGstin(clientId);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!value.trim()) return;
    await addGstin.mutateAsync(value.trim());
    setValue("");
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-2 sm:flex-row sm:items-end">
      <Field label="GSTIN">
        <Input
          value={value}
          onChange={(e) => setValue(e.target.value.toUpperCase())}
          placeholder="27AAAAA0000A1Z0"
          className="w-full font-mono sm:w-56"
          maxLength={15}
        />
      </Field>
      <Button type="submit" loading={addGstin.isPending} disabled={!value.trim()}>
        Add
      </Button>
    </form>
  );
}

function AddPeriodForm({ gstinId }: { gstinId: string }) {
  const [value, setValue] = useState("");
  const addPeriod = useAddPeriod(gstinId);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (value.length !== 6) return;
    await addPeriod.mutateAsync(value);
    setValue("");
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-2 sm:flex-row sm:items-end">
      <Field label="Return period (MMYYYY)">
        <Input
          value={value}
          onChange={(e) => setValue(e.target.value.replace(/\D/g, "").slice(0, 6))}
          placeholder="112025"
          className="w-full tnum sm:w-32"
        />
      </Field>
      <Button
        type="submit"
        variant="outline"
        loading={addPeriod.isPending}
        disabled={value.length !== 6}
      >
        Add period
      </Button>
    </form>
  );
}
