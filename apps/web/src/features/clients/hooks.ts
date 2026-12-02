import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as repo from "@/core/repo";

export function useClients() {
  return useQuery({ queryKey: ["clients"], queryFn: repo.listClients });
}

export function useClientGstins(clientId: string) {
  return useQuery({
    queryKey: ["clients", clientId, "gstins"],
    queryFn: () => repo.listClientGstins(clientId),
    enabled: Boolean(clientId),
  });
}

export function useCreateClient() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (name: string) => repo.createClient(name),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["clients"] }),
  });
}

export function useAddGstin(clientId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (gstin: string) => repo.addGstin(clientId, gstin),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["clients", clientId, "gstins"] });
      queryClient.invalidateQueries({ queryKey: ["clients"] });
    },
  });
}

export function useAddPeriod(gstinId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (fp: string) => repo.addPeriod(gstinId, fp),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["clients"] }),
  });
}

export function useDeleteClient() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => repo.deleteClient(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["clients"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}
