import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { compute } from "@/core/compute";
import * as repo from "@/core/repo";

async function buildPayload(gstinId: string) {
  const gstin = await repo.getGstinRow(gstinId);
  if (!gstin) throw new Error("GSTIN not found");
  const [books, statuses] = await Promise.all([
    repo.listBooksForGstin(gstinId),
    repo.listStatuses(gstinId),
  ]);
  return {
    gstin: gstin.gstin,
    books,
    statuses: statuses.map((status) => ({
      supplier_gstin: status.supplier_gstin,
      supplier_name: status.supplier_name,
      fp: status.fp,
      status: status.status,
      filed_date: status.filed_date,
    })),
  };
}

export function useRule37a(gstinId: string) {
  return useQuery({
    queryKey: ["gstins", gstinId, "rule37a"],
    queryFn: async () => compute.rule37aTracker(await buildPayload(gstinId)),
    enabled: Boolean(gstinId),
  });
}

export function useUpload3bStatus(gstinId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (file: File) => {
      const parsed = await compute.parseStatus3b(file);
      return repo.replaceStatuses(gstinId, parsed.records);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["gstins", gstinId, "rule37a"] }),
  });
}
