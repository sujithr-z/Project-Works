import { createFileRoute, Link, Outlet, useRouterState } from "@tanstack/react-router";
import { useState } from "react";
import { Bell, Camera, History, Home, MapPinned, WifiOff, Wifi } from "lucide-react";
import { BrandLock } from "@/components/chs/brand";
import { LanguageSwitcher } from "@/components/chs/language-switcher";
import { useLang } from "@/lib/i18n";
import { cn } from "@/lib/utils";
import { OfflineBanner } from "@/components/chs/status";
import { createContext, useContext } from "react";

const NetCtx = createContext<{ online: boolean }>({ online: true });
export const useNetwork = () => useContext(NetCtx);

export const Route = createFileRoute("/app")({ component: FarmerShell });

function FarmerShell() {
  const { t } = useLang();
  const [online, setOnline] = useState(true);
  const pathname = useRouterState({ select: (s) => s.location.pathname });

  const nav = [
    { to: "/app", label: t("home"), Icon: Home, exact: true },
    { to: "/app/diagnose", label: t("diagnose"), Icon: Camera, exact: false },
    { to: "/app/history", label: t("history"), Icon: History, exact: false },
    { to: "/app/alerts", label: t("alerts"), Icon: Bell, exact: false },
    { to: "/app/fields", label: t("fields"), Icon: MapPinned, exact: false },
  ] as const;

  return (
    <NetCtx.Provider value={{ online }}>
      <div className="farmer-app-viewport min-h-screen bg-surface-2">
        <div className="farmer-app-container mx-auto flex min-h-screen w-full max-w-[480px] flex-col bg-background shadow-raised">
          <header className="sticky top-0 z-20 border-b border-border bg-surface/95 backdrop-blur">
            <div className="flex items-center justify-between px-4 py-3">
              <BrandLock product="Farmer" />
              <div className="flex items-center gap-2">
                <LanguageSwitcher />
                <button
                  onClick={() => setOnline((v) => !v)}
                  aria-pressed={!online}
                  aria-label="Toggle simulated connectivity"
                  className={cn(
                    "flex size-8 items-center justify-center rounded-full border",
                    online
                      ? "border-verified/30 bg-verified-soft text-verified"
                      : "border-info/30 bg-info-soft text-info",
                  )}
                >
                  {online ? <Wifi className="size-4" /> : <WifiOff className="size-4" />}
                </button>
              </div>
            </div>
            {!online && (
              <div className="px-4 pb-3">
                <OfflineBanner message={t("offline")} />
              </div>
            )}
          </header>

          <main className="flex-1 px-4 py-4 pb-32">
            <Outlet />
          </main>

          <nav className="farmer-bottom-nav fixed bottom-0 inset-x-0 z-30 mx-auto w-full max-w-[480px] border-t border-border bg-surface/95 backdrop-blur-md pb-[env(safe-area-inset-bottom)] shadow-[0_-4px_16px_rgba(20,40,29,0.04)]">
            <ul className="m-0 p-0 list-none grid grid-cols-5 w-full h-16 items-center">
              {nav.map(({ to, label, Icon, exact }) => {
                const active = exact ? pathname === to : pathname.startsWith(to);
                return (
                  <li key={to} className="m-0 p-0 min-w-0 h-full flex items-center justify-center">
                    <Link
                      to={to}
                      activeOptions={{ exact }}
                      aria-current={active ? "page" : undefined}
                      className={cn(
                        "flex h-full w-full flex-col items-center justify-center gap-1 px-1 py-1 text-center transition-all select-none",
                        active ? "text-emerald-700 dark:text-emerald-400" : "text-muted-foreground hover:text-foreground",
                      )}
                    >
                      <span
                        className={cn(
                          "flex size-8 shrink-0 items-center justify-center rounded-full transition-all",
                          active
                            ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/60 dark:text-emerald-200 shadow-xs"
                            : "text-muted-foreground hover:bg-emerald-50/50",
                        )}
                      >
                        <Icon className="size-4.5" strokeWidth={active ? 2.4 : 1.9} />
                      </span>
                      <span className="block w-full truncate text-[10.5px] font-bold leading-none tracking-tight">
                        {label}
                      </span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          </nav>
        </div>
      </div>
    </NetCtx.Provider>
  );
}
