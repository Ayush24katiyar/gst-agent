import { NavLink, Outlet } from "react-router-dom";
import { Building2, LayoutDashboard, ShieldAlert } from "lucide-react";
import { cn } from "@/lib/utils";

const nav = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/clients", label: "Clients", icon: Building2, end: false },
];

export function AppShell() {
  return (
    <div className="flex min-h-screen">
      <aside className="flex w-60 shrink-0 flex-col border-r border-slate-800 bg-brand-950 text-slate-300">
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

        <div className="border-t border-brand-900 px-5 py-4">
          <p className="text-xs font-medium text-slate-400">Local (single tenant)</p>
          <p className="mt-1 flex items-center gap-1.5 text-xs text-amber-400/90">
            <ShieldAlert className="h-3.5 w-3.5" />
            No login yet
          </p>
        </div>
      </aside>

      <main className="min-w-0 flex-1">
        <Outlet />
      </main>
    </div>
  );
}
