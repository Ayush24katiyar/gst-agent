import { useQuery } from "@tanstack/react-query";
import * as repo from "@/core/repo";

export function useDashboard() {
  return useQuery({ queryKey: ["dashboard"], queryFn: repo.getDashboard });
}
