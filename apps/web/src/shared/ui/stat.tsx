import type { ReactNode } from "react";
import { cn } from "@/core/utils";

type Tone = "default" | "success" | "warning" | "danger" | "brand";

const iconTones: Record<Tone, string> = {
  default: "bg-slate-100 text-slate-500",
  success: "bg-emerald-50 text-emerald-600",
  warning: "bg-amber-50 text-amber-600",
  danger: "bg-rose-50 text-rose-600",
  brand: "bg-brand-50 text-brand-600",
};

export function Stat({
  label,
  value,
  hint,
  icon,
  tone = "default",
}: {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
  icon?: ReactNode;
  tone?: Tone;
}) {
  return (
    <div className="card flex items-start justify-between gap-4 px-5 py-4">
      <div className="min-w-0">
        <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
        <p className="mt-1.5 truncate text-2xl font-semibold text-slate-900 tnum">{value}</p>
        {hint && <div className="mt-1 text-xs text-slate-500">{hint}</div>}
      </div>
      {icon && (
        <div className={cn("flex h-9 w-9 shrink-0 items-center justify-center rounded-lg", iconTones[tone])}>
          {icon}
        </div>
      )}
    </div>
  );
}
