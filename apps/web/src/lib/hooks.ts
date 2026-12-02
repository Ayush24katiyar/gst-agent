import { useCallback, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./api";
import type { ImsPlan, Item } from "./types";

const PERIOD_KEY = "period";

export function useDashboard() {
  return useQuery({ queryKey: ["dashboard"], queryFn: api.dashboard });
}

export function useClients() {
  return useQuery({ queryKey: ["clients"], queryFn: api.listClients });
}

export function useClientGstins(clientId: string) {
  return useQuery({
    queryKey: ["clients", clientId, "gstins"],
    queryFn: () => api.clientGstins(clientId),
    enabled: Boolean(clientId),
  });
}

export function usePeriod(periodId: string) {
  return useQuery({
    queryKey: [PERIOD_KEY, periodId],
    queryFn: () => api.period(periodId),
    enabled: Boolean(periodId),
  });
}

export function useSummary(periodId: string) {
  return useQuery({
    queryKey: [PERIOD_KEY, periodId, "summary"],
    queryFn: () => api.summary(periodId),
    enabled: Boolean(periodId),
  });
}

export function useItems(periodId: string, bucket?: string) {
  return useQuery({
    queryKey: [PERIOD_KEY, periodId, "items", bucket ?? ""],
    queryFn: () => api.items(periodId, bucket),
    enabled: Boolean(periodId),
  });
}

export function useItem(itemId: string | null) {
  return useQuery({
    queryKey: ["items", itemId],
    queryFn: () => api.item(itemId as string),
    enabled: Boolean(itemId),
  });
}

export function useItemEvents(itemId: string | null) {
  return useQuery({
    queryKey: ["items", itemId, "events"],
    queryFn: () => api.itemEvents(itemId as string),
    enabled: Boolean(itemId),
  });
}

export function usePairs(periodId: string) {
  return useQuery({
    queryKey: [PERIOD_KEY, periodId, "pairs"],
    queryFn: () => api.pairs(periodId),
    enabled: Boolean(periodId),
  });
}

export function useClaims(periodId: string) {
  return useQuery({
    queryKey: [PERIOD_KEY, periodId, "claims"],
    queryFn: () => api.claims(periodId),
    enabled: Boolean(periodId),
  });
}

export function useCreateClient() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (name: string) => api.createClient(name),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["clients"] }),
  });
}

export function useAddGstin(clientId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (gstin: string) => api.addGstin(clientId, gstin),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["clients", clientId, "gstins"] }),
  });
}

export function useAddPeriod(gstinId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (fp: string) => api.addPeriod(gstinId, fp),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["clients"] }),
  });
}

export function useUpload() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ periodId, kind, file }: { periodId: string; kind: "2b" | "books" | "ims"; file: File }) =>
      api.upload(periodId, kind, file),
    onSuccess: (_data, variables) =>
      qc.invalidateQueries({ queryKey: [PERIOD_KEY, variables.periodId, "summary"] }),
  });
}

export function useRunMatch() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (periodId: string) => api.runMatch(periodId),
    onSuccess: (_data, periodId) => {
      qc.invalidateQueries({ queryKey: [PERIOD_KEY, periodId, "summary"] });
      qc.invalidateQueries({ queryKey: [PERIOD_KEY, periodId, "items"] });
      qc.invalidateQueries({ queryKey: [PERIOD_KEY, periodId, "pairs"] });
    },
  });
}

export function useUpdateItem(periodId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ itemId, patch }: { itemId: string; patch: Record<string, unknown> }) =>
      api.updateItem(itemId, patch),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: [PERIOD_KEY, periodId, "items"] });
      qc.invalidateQueries({ queryKey: [PERIOD_KEY, periodId, "summary"] });
      qc.invalidateQueries({ queryKey: ["items", variables.itemId] });
      qc.invalidateQueries({ queryKey: ["items", variables.itemId, "events"] });
    },
  });
}

export function useDeleteClient() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api.deleteClient(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["clients"] }),
  });
}

export function useCheckClaim(periodId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (plannedCredit: number) => api.checkClaim(periodId, plannedCredit),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: [PERIOD_KEY, periodId, "claims"] });
      qc.invalidateQueries({ queryKey: [PERIOD_KEY, periodId, "summary"] });
    },
  });
}

export function useRule37a(gstinId: string) {
  return useQuery({
    queryKey: ["gstins", gstinId, "rule37a"],
    queryFn: () => api.rule37a(gstinId),
    enabled: Boolean(gstinId),
  });
}

export function useUpload3bStatus(gstinId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => api.upload3bStatus(gstinId, file),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["gstins", gstinId, "rule37a"] }),
  });
}

/**
 * IMS action suggestions. The compute endpoint is a POST but deterministic and
 * side-effect free, so the plan lives in component state and re-runs on demand.
 */
export function useImsPlan(periodId: string) {
  const [plan, setPlan] = useState<ImsPlan | null>(null);
  const mutation = useMutation({
    mutationFn: () => api.imsActions(periodId),
    onSuccess: (data) => setPlan(data),
  });
  const rerun = useCallback(() => mutation.mutate(), [mutation]);
  return {
    plan,
    isLoading: mutation.isPending && !plan,
    isError: mutation.isError,
    error: mutation.error,
    rerun,
  };
}

export type { Item };
