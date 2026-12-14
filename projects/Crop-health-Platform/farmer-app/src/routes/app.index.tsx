import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { AlertTriangle, ArrowRight, Camera, CheckCircle2, Sprout } from "lucide-react";
import { alertsApi, fieldsApi, observationsApi, type Alert, type Field, type Observation as ApiObservation } from "@/lib/api";
import { relTime } from "@/lib/mock-data";
import { ObservationCard } from "@/components/chs/observation-card";
import { EmptyState, StatusBadge } from "@/components/chs/status";
import { useLang } from "@/lib/i18n";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/app/")({
  head: () => ({
    meta: [
      { title: "Home — CropWatch Farmer App" },
      {
        name: "description",
        content: "See what is happening to your crops and what to do next, in one screen.",
      },
      { property: "og:title", content: "Home — CropWatch Farmer App" },
      {
        property: "og:description",
        content: "Crop status, priority alerts and verified advisories for your fields.",
      },
    ],
  }),
  component: FarmerHome,
});

function FarmerHome() {
  const { t } = useLang();
  const [fields, setFields] = useState<Field[]>([]);
  const [observations, setObservations] = useState<ApiObservation[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([fieldsApi.list(), observationsApi.list(), alertsApi.active()])
      .then(([loadedFields, loadedObservations, loadedAlerts]) => {
        setFields(loadedFields);
        setObservations(loadedObservations);
        setAlerts(loadedAlerts);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load dashboard data."));
  }, []);

  const recent = observations.slice(0, 3).map((observation) => toCardObservation(observation, fields));
  const topAlert = alerts[0];
  const verifiedAdvisory = observations.find((o) => o.expert_status === "confirmed" || o.expert_status === "corrected");
  const user = typeof window !== "undefined" ? JSON.parse(localStorage.getItem("cropguard_user") || "{}") : {};
  const farmerName = user.name || "Farmer";

  return (
    <div className="space-y-6">
      {error && <p className="rounded-lg border border-critical/30 bg-critical-soft p-3 text-sm text-critical">{error}</p>}
      <section>
        <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Namaskaram, {farmerName}</p>
        <h1 className="mt-1 text-2xl font-extrabold leading-tight">{t("whatsHappening")}</h1>
      </section>

      {/* Crop status summary */}
      <section className="grid grid-cols-3 gap-2.5">
        {[
          {
            label: "Affected",
            n: fields.filter((f) => observations.some((o) => o.field_id === f.id && ["High", "Severe"].includes(o.severity || ""))).length,
            tone: "critical",
            cardClass: "bg-rose-50/90 border-rose-200/80 dark:bg-rose-950/30 dark:border-rose-800/40",
            numClass: "text-rose-600 dark:text-rose-400",
            labelClass: "text-rose-800/80 dark:text-rose-300/80",
          },
          {
            label: "Watch",
            n: fields.filter((f) => observations.some((o) => o.field_id === f.id)).length,
            tone: "pending",
            cardClass: "bg-amber-50/90 border-amber-200/80 dark:bg-amber-950/30 dark:border-amber-800/40",
            numClass: "text-amber-600 dark:text-amber-400",
            labelClass: "text-amber-800/80 dark:text-amber-300/80",
          },
          {
            label: "Healthy",
            n: Math.max(0, fields.length - fields.filter((f) => observations.some((o) => o.field_id === f.id)).length),
            tone: "verified",
            cardClass: "bg-emerald-50/90 border-emerald-200/80 dark:bg-emerald-950/30 dark:border-emerald-800/40",
            numClass: "text-emerald-600 dark:text-emerald-400",
            labelClass: "text-emerald-800/80 dark:text-emerald-300/80",
          },
        ].map((s) => (
          <div key={s.label} className={cn("rounded-xl border p-3 text-center shadow-xs transition-all", s.cardClass)}>
            <div className={cn("num text-2xl font-black tracking-tight", s.numClass)}>
              {s.n}
            </div>
            <div className={cn("text-[11px] font-semibold mt-0.5", s.labelClass)}>{s.label} fields</div>
          </div>
        ))}
      </section>

      {/* Primary action */}
      <Link
        to="/app/diagnose"
        className="group relative flex items-center gap-4 overflow-hidden rounded-2xl bg-gradient-to-r from-emerald-800 via-emerald-700 to-green-700 px-5 py-5 text-white shadow-lg shadow-emerald-900/20 transition-all hover:shadow-xl hover:shadow-emerald-900/30 active:scale-[0.99]"
      >
        <span className="flex size-14 shrink-0 items-center justify-center rounded-2xl bg-white/15 backdrop-blur-xs ring-1 ring-white/30 transition-transform group-hover:scale-105">
          <Camera className="size-7 text-emerald-100" />
        </span>
        <span className="flex-1">
          <span className="block text-xl font-extrabold leading-tight text-white">{t("diagnoseCrop")}</span>
          <span className="block text-xs font-medium text-emerald-100/90 mt-0.5">Photo, field and location — under a minute</span>
        </span>
        <ArrowRight className="size-6 text-emerald-200 transition-transform group-hover:translate-x-1" />
      </Link>

      {/* Priority alert */}
      {topAlert && (
        <Link
          to="/app/alerts"
          className="block rounded-lg border border-critical/30 bg-critical-soft p-4"
        >
          <div className="flex items-center gap-2">
            <AlertTriangle className="size-4 text-critical" />
            <span className="text-[11px] font-bold uppercase tracking-wider text-critical">
              High priority alert · {relTime(topAlert.detected_at)}
            </span>
          </div>
            <h2 className="mt-2 text-base font-bold leading-snug">{topAlert.diagnosis || "Crop health risk detected"}</h2>
            <p className="mt-1 text-sm leading-snug text-foreground/80">{topAlert.case_count} nearby case{topAlert.case_count === 1 ? "" : "s"} detected.</p>
        </Link>
      )}

      {/* Next action */}
      <section>
        <h2 className="text-lg font-bold">{t("nextStep")}</h2>
        {verifiedAdvisory ? (
          <Link
            to="/app/result/$id"
            params={{ id: verifiedAdvisory.id } as any}
            className="field-card mt-3 block p-4"
          >
            <div className="flex items-center justify-between gap-2">
              <StatusBadge status="verified" size="sm" />
              <span className="num text-[11px] text-muted-foreground">{verifiedAdvisory.id}</span>
            </div>
            <p className="mt-2 text-sm font-semibold">
              {verifiedAdvisory.diagnosis || "No disease detected"} in {fields.find((f) => f.id === verifiedAdvisory.field_id)?.name || "your field"}
            </p>
            <p className="mt-1 line-clamp-2 text-sm text-muted-foreground">
              Verified observation submitted on {new Date(verifiedAdvisory.submitted_at).toLocaleDateString()}
            </p>
            <span className="mt-3 inline-flex items-center gap-1.5 text-sm font-bold text-primary">
              Open verified advisory <ArrowRight className="size-4" />
            </span>
          </Link>
        ) : (
          <div className="mt-3">
            <EmptyState
              icon={CheckCircle2}
              title="No verified advisory available yet"
              body="Once an agricultural officer reviews your latest observation, the advisory will appear here."
            />
          </div>
        )}
      </section>

      {/* Recent observations */}
      <section>
        <div className="flex items-baseline justify-between">
          <h2 className="text-lg font-bold">Recent observations</h2>
          <Link to="/app/history" className="text-sm font-semibold text-primary">
            View all
          </Link>
        </div>
        <div className="mt-3 space-y-3">
          {recent.length ? (
            recent.map((o) => <ObservationCard key={o.id} obs={o} />)
          ) : (
            <EmptyState
              icon={Sprout}
              title="No observations yet"
              body="Your submitted crop photos and results will be listed here."
            />
          )}
        </div>
      </section>
    </div>
  );
}

function toCardObservation(o: ApiObservation, fields: Field[]) {
  return {
    id: o.id,
    disease: o.diagnosis || "No disease detected",
    diseaseCode: undefined,
    severity: (o.severity || "Low").toLowerCase() as "low" | "moderate" | "high" | "severe",
    confidence: o.confidence ?? 0,
    submittedAt: o.submitted_at,
    imageUrl: o.thumbnail_url || o.image_url,
    status: o.expert_status === "confirmed" || o.expert_status === "corrected" ? "verified" as const : o.expert_status === "rejected" ? "rejected" as const : "pending" as const,
    sync: "uploaded" as const,
    fieldId: o.field_id,
    fieldName: fields.find((f) => f.id === o.field_id)?.name || o.field_id,
    crop: o.crop,
    village: "—",
    district: "—",
    lat: o.location.coordinates[1],
    lng: o.location.coordinates[0],
    hasAdvisory: false,
    hasVoiceNote: false,
    boxes: [],
  };
}
