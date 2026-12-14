import React from "react";
import { Link, Outlet, useLocation } from "react-router-dom";
import {
  LayoutGrid,
  Map,
  Siren,
  ClipboardCheck,
  ListTree,
  Sprout,
  BarChart3,
  Activity,
} from "lucide-react";
import { BrandLock } from "@/components/chs/brand";
import { cn } from "@/lib/utils";

export default function DashboardLayout() {
  const location = useLocation();
  const pathname = location.pathname;

  const nav = [
    { to: "/dashboard", label: "Overview", Icon: LayoutGrid, exact: true },
    { to: "/dashboard/map", label: "Surveillance Map", Icon: Map, exact: false },
    { to: "/dashboard/alerts", label: "Priority Alerts", Icon: Siren, exact: false },
    { to: "/dashboard/validation", label: "Validation Queue", Icon: ClipboardCheck, exact: false },
    { to: "/dashboard/observations", label: "Observations", Icon: ListTree, exact: false },
    { to: "/dashboard/fields", label: "Fields / Digital Twin", Icon: Sprout, exact: false },
    { to: "/dashboard/analytics", label: "Analytics", Icon: BarChart3, exact: false },
  ];

  return (
    <div className="flex min-h-screen bg-[#f8f7fd] text-[#140e28] font-sans antialiased">
      {/* Desktop Deep Intelligence Purple Sidebar */}
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col bg-[#100c22] text-[#ede9fe] border-r border-[#261d4e] lg:flex z-30 shadow-xl">
        <div className="px-5 py-5 border-b border-[#261d4e]/80">
          <BrandLock product="SURVEILLANCE CONSOLE" inverted />
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {nav.map(({ to, label, Icon, exact, badge }) => {
            const active = exact ? pathname === to || pathname === "/" : pathname.startsWith(to);
            return (
              <Link
                key={to}
                to={to}
                className={cn(
                  "flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-xs font-bold transition-all",
                  active
                    ? "bg-[#281c56] text-white shadow-md shadow-purple-950/50 border border-[#4c3596]/50"
                    : "text-[#c4b5fd]/75 hover:bg-[#1a1338] hover:text-white",
                )}
              >
                <Icon className={cn("size-4 shrink-0", active ? "text-[#c084fc]" : "text-[#8b5cf6]/80")} />
                <span className="flex-1 truncate">{label}</span>
                {badge ? (
                  <span className="num rounded-full bg-[#4c1d95] px-2 py-0.5 text-[10px] font-bold text-[#e9d5ff]">
                    {badge}
                  </span>
                ) : null}
              </Link>
            );
          })}
        </nav>

        {/* Footer District Status */}
        <div className="border-t border-[#261d4e] p-4 text-[11px] text-[#c4b5fd]/80 bg-[#0c091a]">
          <div className="flex items-center gap-2">
            <Activity className="size-3.5 text-[#c084fc] animate-pulse" />
            Kerala Pilot · District: Palakkad
          </div>
        </div>
      </aside>

      {/* Main Screen Body */}
      <div className="flex min-w-0 flex-1 flex-col bg-[#f8f7fd]">
        {/* Mobile Header */}
        <header className="border-b border-[#261d4e] bg-[#100c22] text-white px-4 py-3 lg:hidden sticky top-0 z-40 shadow-md">
          <div className="flex items-center justify-between">
            <BrandLock product="SURVEILLANCE CONSOLE" inverted />
          </div>
          <div className="mt-2.5 flex gap-1.5 overflow-x-auto pb-1 scrollbar-none">
            {nav.map(({ to, label }) => {
              const active = pathname === to || (to === "/dashboard" && pathname === "/");
              return (
                <Link
                  key={to}
                  to={to}
                  className={cn(
                    "shrink-0 rounded-lg px-3 py-1.5 text-xs font-bold whitespace-nowrap transition",
                    active
                      ? "bg-[#281c56] text-white border border-[#4c3596]"
                      : "bg-[#1a1338] text-[#c4b5fd]/80",
                  )}
                >
                  {label}
                </Link>
              );
            })}
          </div>
        </header>

        <main className="min-w-0 flex-1 px-5 py-6 md:px-8 max-w-7xl w-full mx-auto">

          <Outlet />
        </main>
      </div>
    </div>
  );
}
