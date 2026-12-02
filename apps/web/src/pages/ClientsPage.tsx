import { useState } from "react";
import { Link } from "react-router-dom";
import { Building2, Plus, Trash2 } from "lucide-react";
import { useClients, useCreateClient, useDeleteClient } from "@/features/clients/hooks";
import { formatNumber } from "@/core/format";
import { PageHeader } from "@/app/PageHeader";
import { Button } from "@/shared/ui/button";
import { Card } from "@/shared/ui/card";
import { EmptyState, Skeleton } from "@/shared/ui/feedback";
import { Field, Input } from "@/shared/ui/form";
import { Modal } from "@/shared/ui/modal";
import { Tbody, Td, Th, Thead, Tr, Table } from "@/shared/ui/table";

export function ClientsPage() {
  const { data: clients, isLoading, error } = useClients();
  const createClient = useCreateClient();
  const deleteClient = useDeleteClient();
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    await createClient.mutateAsync(name.trim());
    setName("");
    setOpen(false);
  }

  async function remove(id: string, clientName: string) {
    if (!window.confirm(`Delete ${clientName} and all its GSTINs, periods and data?`)) return;
    await deleteClient.mutateAsync(id);
  }

  return (
    <>
      <PageHeader
        title="Clients"
        description="Every client, its GSTINs and return periods."
        actions={
          <Button onClick={() => setOpen(true)}>
            <Plus className="h-4 w-4" /> New client
          </Button>
        }
      />

      <div className="px-4 py-4 sm:px-8 sm:py-6">
        <Card>
          {isLoading && (
            <div className="space-y-3 p-5">
              <Skeleton className="h-9 w-full" />
              <Skeleton className="h-9 w-full" />
              <Skeleton className="h-9 w-full" />
            </div>
          )}
          {error && (
            <EmptyState title="Could not load clients" description={String(error)} icon={Building2} />
          )}
          {clients && clients.length === 0 && (
            <EmptyState
              title="No clients yet"
              description="Create a client, add a GSTIN, then create a return period to start reconciling."
              icon={Building2}
              action={
                <Button onClick={() => setOpen(true)}>
                  <Plus className="h-4 w-4" /> New client
                </Button>
              }
            />
          )}
          {clients && clients.length > 0 && (
            <>
              <ul className="divide-y divide-slate-100 md:hidden">
                {clients.map((c) => (
                  <li key={c.id} className="flex items-center gap-2 px-4 py-3">
                    <Link to={`/clients/${c.id}`} className="min-w-0 flex-1 active:opacity-70">
                      <p className="truncate font-medium text-brand-700">{c.name}</p>
                      <p className="mt-0.5 text-xs text-slate-400">
                        {formatNumber(c.gstin_count)} GSTIN · {formatNumber(c.period_count)} period
                        {c.period_count === 1 ? "" : "s"}
                      </p>
                    </Link>
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => remove(c.id, c.name)}
                      aria-label={`Delete ${c.name}`}
                    >
                      <Trash2 className="h-4 w-4 text-slate-400" />
                    </Button>
                  </li>
                ))}
              </ul>

              <div className="hidden md:block">
                <Table>
                  <Thead>
                    <Tr>
                      <Th>Client</Th>
                      <Th className="text-right">GSTINs</Th>
                      <Th className="text-right">Periods</Th>
                      <Th className="w-24" />
                    </Tr>
                  </Thead>
                  <Tbody>
                    {clients.map((c) => (
                      <Tr key={c.id}>
                        <Td>
                          <Link
                            to={`/clients/${c.id}`}
                            className="font-medium text-brand-700 hover:underline"
                          >
                            {c.name}
                          </Link>
                        </Td>
                        <Td className="text-right tnum">{formatNumber(c.gstin_count)}</Td>
                        <Td className="text-right tnum">{formatNumber(c.period_count)}</Td>
                        <Td className="text-right">
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => remove(c.id, c.name)}
                            aria-label={`Delete ${c.name}`}
                          >
                            <Trash2 className="h-4 w-4 text-slate-400" />
                          </Button>
                        </Td>
                      </Tr>
                    ))}
                  </Tbody>
                </Table>
              </div>
            </>
          )}
        </Card>
      </div>

      <Modal open={open} onClose={() => setOpen(false)} title="New client">
        <form onSubmit={submit} className="space-y-4">
          <Field label="Client name">
            <Input
              autoFocus
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Acme Traders"
            />
          </Field>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={createClient.isPending} disabled={!name.trim()}>
              Create client
            </Button>
          </div>
        </form>
      </Modal>
    </>
  );
}
