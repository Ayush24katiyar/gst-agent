import { useCallback, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ApiError, compute } from "@/core/compute";
import * as repo from "@/core/repo";
import type { ImsPlan } from "@/core/types";

const PERIOD_KEY = "period";

export function usePeriod(periodId: string) {
  return useQuery({
    queryKey: [PERIOD_KEY, periodId],
    queryFn: () => repo.getPeriod(periodId),
    enabled: Boolean(periodId),
  });
}

export function useSummary(periodId: string) {
  return useQuery({
    queryKey: [PERIOD_KEY, periodId, "summary"],
    queryFn: () => repo.getSummary(periodId),
    enabled: Boolean(periodId),
  });
}

export function useItems(periodId: string, bucket?: string) {
  return useQuery({
    queryKey: [PERIOD_KEY, periodId, "items", bucket ?? ""],
    queryFn: () => repo.listItems(periodId, bucket),
    enabled: Boolean(periodId),
  });
}

export function useItem(itemId: string | null) {
  return useQuery({
    queryKey: ["items", itemId],
    queryFn: () => repo.getItem(itemId as string),
    enabled: Boolean(itemId),
  });
}

export function useItemEvents(itemId: string | null) {
  return useQuery({
    queryKey: ["items", itemId, "events"],
    queryFn: () => repo.listItemEvents(itemId as string),
    enabled: Boolean(itemId),
  });
}

export function usePairs(periodId: string) {
  return useQuery({
    queryKey: [PERIOD_KEY, periodId, "pairs"],
    queryFn: () => repo.listPairs(periodId),
    enabled: Boolean(periodId),
  });
}

export function useClaims(periodId: string) {
  return useQuery({
    queryKey: [PERIOD_KEY, periodId, "claims"],
    queryFn: () => repo.listClaims(periodId),
    enabled: Boolean(periodId),
  });
}

export function useUpload() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({
      periodId,
      kind,
      file,
    }: {
      periodId: string;
      kind: "2b" | "books" | "ims";
      file: File;
    }) => {
      const period = await repo.getPeriod(periodId);
      const parsed = await compute.parse(kind, file, period.fp);
      return repo.replaceUpload(periodId, kind, file.name, parsed.checksum, parsed.records);
    },
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({ queryKey: [PERIOD_KEY, variables.periodId, "summary"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export function useRunMatch() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (periodId: string) => {
      const invoices = await repo.listInvoices(periodId);
      const twoB = invoices.filter((invoice) => invoice.source === "2B");
      const books = invoices.filter((invoice) => invoice.source === "books");
      if (twoB.length === 0 || books.length === 0) {
        throw new Error("Upload both GSTR-2B and the purchase register first");
      }
      const result = await compute.match(twoB, books);
      return repo.saveMatchRun(periodId, result);
    },
    onSuccess: (_data, periodId) => {
      queryClient.invalidateQueries({ queryKey: [PERIOD_KEY, periodId, "summary"] });
      queryClient.invalidateQueries({ queryKey: [PERIOD_KEY, periodId, "items"] });
      queryClient.invalidateQueries({ queryKey: [PERIOD_KEY, periodId, "pairs"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export function useUpdateItem(periodId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      itemId,
      patch,
    }: {
      itemId: string;
      patch: Record<string, unknown>;
    }) => repo.updateItem(itemId, patch),
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({ queryKey: [PERIOD_KEY, periodId, "items"] });
      queryClient.invalidateQueries({ queryKey: [PERIOD_KEY, periodId, "summary"] });
      queryClient.invalidateQueries({ queryKey: ["items", variables.itemId] });
      queryClient.invalidateQueries({ queryKey: ["items", variables.itemId, "events"] });
    },
  });
}

export function useCheckClaim(periodId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (plannedCredit: number) => {
      const invoices = await repo.listInvoices(periodId);
      const result = await compute.checkClaim(
        invoices.filter((invoice) => invoice.source === "2B"),
        plannedCredit,
      );
      await repo.addClaim(periodId, result);
      return result;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [PERIOD_KEY, periodId, "claims"] });
      queryClient.invalidateQueries({ queryKey: [PERIOD_KEY, periodId, "summary"] });
    },
  });
}

function isMissingIms(error: unknown): boolean {
  return error instanceof ApiError && error.message.toLowerCase().includes("ims");
}

/**
 * IMS action suggestions. The compute endpoint is deterministic and stateless,
 * so the plan lives in component state and re-runs on demand.
 */
export function useImsPlan(periodId: string) {
  const [plan, setPlan] = useState<ImsPlan | null>(null);
  const mutation = useMutation({
    mutationFn: async () => {
      const [period, invoices] = await Promise.all([
        repo.getPeriod(periodId),
        repo.listInvoices(periodId),
      ]);
      const ims = invoices.filter((invoice) => invoice.source === "ims");
      if (ims.length === 0) throw new Error("Upload the IMS download first (kind=ims)");
      return compute.imsPlan({
        gstin: period.gstin,
        period_fp: period.fp,
        ims,
        books: invoices.filter((invoice) => invoice.source === "books"),
      });
    },
    onSuccess: (data) => setPlan(data),
  });
  const rerun = useCallback(() => mutation.mutate(), [mutation]);
  return {
    plan,
    isLoading: mutation.isPending && !plan,
    isError: mutation.isError,
    error: mutation.error,
    isMissingIms: isMissingIms(mutation.error),
    rerun,
  };
}
