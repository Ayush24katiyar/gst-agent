import { useRef, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  Building2,
  CloudDownload,
  CloudUpload,
  LayoutDashboard,
  ShieldCheck,
} from "lucide-react";
import { downloadWorkspace, restoreWorkspace } from "@/core/backup";
import { getSession } from "@/core/session";
import { cn } from "@/core/utils";

const nav = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/clients", label: "Clients", icon: Building2, end: false },
];

export function AppShell() {
  const session = getSession();
  const [busy, setBusy] = useState<"backup" | "restore" | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  function flash(text: string) {
    setNotice(text);
    window.setTimeout(() => setNotice(null), 2500);
  }

  async function backup() {
    setBusy("backup");
    try {
      await downloadWorkspace();
      flash("Workspace backup downloaded");
    } catch (error) {
      flash(error instanceof Error ? error.message : String(error));
    } finally {
      setBusy(null);
    }
  }

  async function restore(file: File | undefined) {
    if (!file) return;
    const confirmed = window.confirm(
      "Restore this workspace? It replaces every client and period currently stored in this browser.",
    );
    if (!confirmed) {
      if (fileRef.current) fileRef.current.value = "";
      return;
    }
    setBusy("restore");
    try {
      await restoreWorkspace(file);
      flash("Workspace restored — reloading…");
      window.setTimeout(() => window.location.reload(), 600);
    } catch (error) {
      flash(error instanceof Error ? error.message : String(error));
    } finally {
      setBusy(null);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  const backupButtons = (
    <div className="flex items-center gap-2">
      <button
        type="button"
        onClick={backup}
        disabled={busy !== null}
        className="inline-flex items-center gap-1.5 rounded-md px-2 py-1.5 text-xs font-medium transition hover:bg-brand-900 disabled:opacity-50"
        title="Download a JSON backup of this workspace"
      >
        <CloudDownload className="h-3.5 w-3.5" /> Backup
      </button>
      <button
        type="button"
        onClick={() => fileRef.current?.click()}
        disabled={busy !== null}
        className="inline-flex items-center gap-1.5 rounded-md px-2 py-1.5 text-xs font-medium transition hover:bg-brand-900 disabled:opacity-50"
        title="Restore a workspace backup from your machine"
      >
        <CloudUpload className="h-3.5 w-3.5" /> Restore
      </button>
    </div>
  );

  return (
    <div className="min-h-screen md:flex">
      {/* Desktop sidebar */}
      <aside className="hidden w-60 shrink-0 flex-col border-r border-slate-800 bg-brand-950 text-slate-300 md:flex">
        <div className="flex items-center gap-3 px-5 py-5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white">
            <Building2 className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-semibold text-white">GST ITC</p>
            <p className="text-xs text-slate-400">Resolution workspace</p>
          </div>
        </div>

        <nav className="mt-2 flex-1 space-y-1 px-3">
          {nav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition",
                  isActive
                    ? "bg-brand-800 text-white"
                    : "text-slate-400 hover:bg-brand-900 hover:text-white",
                )
              }
            >
              <item.icon className="h-4 w-4" />
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="space-y-2 border-t border-brand-900 px-4 py-4">
          <p className="truncate text-xs font-medium text-slate-300" title={session.name}>
            {session.name}
          </p>
          <p className="flex items-center gap-1.5 text-xs text-emerald-400/90">
            <ShieldCheck className="h-3.5 w-3.5" /> Data stored on this device
          </p>
          {backupButtons}
        </div>
      </aside>

      {/* Mobile top bar */}
      <header className="sticky top-0 z-40 flex items-center justify-between gap-3 border-b border-brand-900 bg-brand-950 px-4 py-2.5 text-slate-300 md:hidden">
        <div className="flex min-w-0 items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-white">
            <Building2 className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold text-white">GST ITC</p>
            <p className="truncate text-[11px] text-slate-400">Stored on this device</p>
          </div>
        </div>
        {backupButtons}
      </header>

      <main className="min-w-0 flex-1 pb-20 md:pb-0">
        <Outlet />
      </main>

      {/* Mobile bottom navigation */}
      <nav
        className="fixed inset-x-0 bottom-0 z-40 border-t border-slate-200 bg-white/95 backdrop-blur md:hidden"
        style={{ paddingBottom: "env(safe-area-inset-bottom)" }}
      >
        <div className="grid grid-cols-2">
          {nav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                cn(
                  "flex flex-col items-center gap-0.5 py-2.5 text-[11px] font-medium transition",
                  isActive ? "text-brand-700" : "text-slate-500",
                )
              }
            >
              <item.icon className="h-5 w-5" />
              {item.label}
            </NavLink>
          ))}
        </div>
      </nav>

      <input
        ref={fileRef}
        type="file"
        accept=".json,application/json"
        className="hidden"
        onChange={(event) => restore(event.target.files?.[0])}
      />

      {notice && (
        <div className="fixed bottom-24 left-1/2 z-50 -translate-x-1/2 rounded-lg bg-slate-900 px-4 py-2 text-sm text-white shadow-lg md:bottom-6">
          {notice}
        </div>
      )}
    </div>
  );
}
