import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { AlertTriangle, BellOff, Info, ShieldCheck } from "lucide-react";
import { alertsApi, type Alert } from "@/lib/api";
import { fmtTime } from "@/lib/mock-data";
import { EmptyState, StatusBadge } from "@/components/chs/status";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/app/alerts")({
  head: () => ({
    meta: [
      { title: "Alerts — CropWatch Farmer App" },
      {
        name: "description",
        content: "Priority disease alerts and regional warnings issued for your district.",
      },
      { property: "og:title", content: "Alerts — CropWatch Farmer App" },
      {
        property: "og:description",
        content: "Outbreak warnings and weather-driven risk notices for your fields.",
      },
    ],
  }),
  component: AlertsPage,
});

const TONE = {
  high: { wrap: "border-critical/30 bg-critical-soft", text: "text-critical", Icon: AlertTriangle, label: "High priority" },
  warning: { wrap: "border-pending/30 bg-pending-soft", text: "text-pending", Icon: AlertTriangle, label: "Warning" },
  info: { wrap: "border-info/30 bg-info-soft", text: "text-info", Icon: Info, label: "Information" },
} as const;

function AlertsPage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    alertsApi.active()
      .then(setAlerts)
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load alerts."))
      .finally(() => setLoading(false));
  }, []);

  const rows = alerts.map((a) => ({
    ...a,
    priority: ["high", "severe", "critical"].includes((a.severity || "").toLowerCase()) ? "high" as const : "warning" as const,
    title: `${a.diagnosis || "Crop health risk"} detected`,
    body: `${a.case_count} case${a.case_count === 1 ? "" : "s"} near ${a.field_name || "your fields"}. Risk score ${Math.round(a.risk_score)}.`,
    issuedAt: a.detected_at,
    verified: a.status !== "active",
    district: a.field_name || "Regional surveillance",
  }));

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-extrabold">Alerts</h1>

      {loading && <p className="text-sm text-muted-foreground">Loading alerts…</p>}
      {error && <p className="rounded-lg border border-critical/30 bg-critical-soft p-3 text-sm text-critical">{error}</p>}
      {!loading && rows.length === 0 ? (
        <EmptyState
          icon={BellOff}
          title="No active alerts"
          body="You'll be notified here when a disease cluster is detected near your fields."
        />
      ) : (
        <ul className="space-y-3">
          {rows.map((a) => {
            const tone = TONE[a.priority];
            return (
              <li key={a.id} className={cn("rounded-lg border p-4", tone.wrap)}>
                <div className="flex items-center justify-between gap-2">
                  <span className={cn("inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider", tone.text)}>
                    <tone.Icon className="size-3.5" /> {tone.label}
                  </span>
                  <span className="num text-[11px] text-muted-foreground">{fmtTime(a.issuedAt)}</span>
                </div>
                <h2 className="mt-2 text-base font-bold leading-snug">{a.title}</h2>
                <p className="mt-1 text-sm leading-snug text-foreground/85">{a.body}</p>
                <div className="mt-3 flex items-center gap-2">
                  {a.verified ? (
                    <StatusBadge status="verified" size="sm" label="Issued by district officer" />
                  ) : (
                    <StatusBadge status="pending" size="sm" label="Automated watch — not yet verified" />
                  )}
                  <span className="text-[11px] text-muted-foreground">{a.district}</span>
                </div>
              </li>
            );
          })}
        </ul>
      )}

      <p className="flex items-start gap-2 rounded-lg bg-surface-2 p-3 text-xs text-muted-foreground">
        <ShieldCheck className="mt-px size-4 shrink-0 text-verified" />
        Alerts marked as automated come from cluster detection and are still being reviewed by an
        agricultural officer.
      </p>
    </div>
  );
}
