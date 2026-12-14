import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AlertTriangle, ArrowUpRight, CircleAlert } from "lucide-react";
import { SurveillanceMap, markersFromData } from "@/components/chs/surveillance-map";
import { EmptyState, RiskPill, SeverityIndicator, StatusBadge } from "@/components/chs/status";
import { dashboardApi } from "@/services/dashboardApi";
import { cn, formatDiseaseName } from "@/lib/utils";

export default function AlertsPage() {
  const [searchParams] = useSearchParams();
  const [events, setEvents] = useState([]);
  const [observations, setObservations] = useState([]);
  const [selected, setSelected] = useState(searchParams.get("event"));
  const [isRefreshing, setIsRefreshing] = useState(false);

  const loadAlertsData = async () => {
    try {
      setIsRefreshing(true);
      const [alerts, rows] = await Promise.all([dashboardApi.getAlerts(), dashboardApi.getObservations()]);
      const mapped = alerts.map((a) => ({
        id: a.id,
        type: "alert",
        disease: formatDiseaseName(a.diagnosis) || a.event_type || "Crop health alert",
        area: a.field_name || a.field_id || "Field area",
        district: "",
        cases: a.case_count || 0,
        radiusKm: a.radius_km || 0,
        windowHours: (a.window_days || 0) * 24,
        spatialRisk: a.spatial_score || 0,
        weatherRisk: a.weather_score || 0,
        diagnosticConfidence: a.confidence_score || 0,
        severity: (a.severity || "low").toLowerCase(),
        risk: riskLevel(a.risk_score),
        pendingValidation: 0,
        detectedAt: a.detected_at,
      }));
      setEvents(mapped);
      setObservations(rows.map((o) => ({
        id: o.id,
        eventId: alerts.find((a) => a.observation_id === o.id)?.id || null,
        fieldName: o.field_id,
        crop: o.crop,
        village: "",
        status: ["confirmed", "corrected"].includes(o.expert_status) ? "verified" : o.expert_status,
        severity: (o.severity || "low").toLowerCase(),
      })));
      setSelected((prev) => prev || (mapped[0]?.id ?? null));
    } catch (e) {
      console.error(e);
    } finally {
      setIsRefreshing(false);
    }
  };

  useEffect(() => {
    loadAlertsData();
    const timer = setInterval(loadAlertsData, 20000);
    return () => clearInterval(timer);
  }, []);

  const event = events.find((e) => e.id === selected) || events[0];
  const related = observations.filter((o) => o.eventId === selected);

  return (
    <div className="space-y-5 pb-12">
      {/* Header */}
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-stone-900">Priority alerts</h1>
          <p className="text-sm text-stone-500 mt-0.5">
            Automatically detected clusters, ranked by spatial and environmental risk.
          </p>
        </div>
        {isRefreshing && <span className="text-xs font-semibold text-purple-600 animate-pulse">Updating live alerts…</span>}
      </header>

      {events.length === 0 ? (
        <div className="field-card p-8 bg-white">
          <EmptyState
            icon={AlertTriangle}
            title="No active priority events"
            body="No spatial disease clusters require high-priority intervention right now. Routine field observations continue across all monitored sectors."
          />
        </div>
      ) : (
        <div className="grid gap-4 xl:grid-cols-[340px_1fr]">
          {/* Left: Event Selection List */}
          <ul className="space-y-2">
            {events.map((e) => (
              <li key={e.id}>
                <button
                  type="button"
                  onClick={() => setSelected(e.id)}
                  className={cn(
                    "field-card w-full p-3.5 text-left transition bg-white",
                    selected === e.id
                      ? "border-[#7c3aed] ring-1 ring-[#7c3aed]/30 bg-purple-50/20"
                      : "hover:border-purple-200",
                  )}
                >

                  <div className="flex items-center justify-between gap-2">
                    <span className="num text-[11px] font-semibold text-stone-400">{e.id}</span>
                    <RiskPill risk={e.risk} />
                  </div>
                  <p className="mt-1.5 text-sm font-bold text-stone-900 leading-tight">{e.disease}</p>
                  <p className="text-xs text-stone-500 mt-0.5">{e.area}</p>
                  <div className="mt-2.5 flex items-center justify-between text-xs text-stone-500">
                    <span className="num font-semibold text-stone-600">
                      {e.cases} cases · {e.radiusKm} km
                    </span>
                    <span className="num text-[11px] text-stone-400">
                      {relTime(e.detectedAt)}
                    </span>
                  </div>
                </button>
              </li>
            ))}
          </ul>

          {/* Right Section: Active Event Details + Map + Related Observations */}
          {event && (
            <div className="space-y-4">
              <div className="field-card p-5 bg-white">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>

                  <div className="flex items-center gap-2">
                    <span
                      className={cn(
                        "inline-flex items-center gap-1.5 rounded px-2 py-0.5 text-[11px] font-bold uppercase tracking-wider",
                        event.type === "outbreak"
                          ? "bg-red-600 text-white"
                          : "bg-amber-100 text-amber-800 border border-amber-300",
                      )}
                    >
                      {event.type === "outbreak" ? <AlertTriangle className="size-3" /> : <CircleAlert className="size-3" />}
                      {event.type}
                    </span>
                    <span className="num text-xs text-stone-400 font-semibold">{event.id}</span>
                  </div>
                  <h2 className="mt-2 text-xl font-bold text-stone-900">{event.disease}</h2>
                  <p className="text-sm text-stone-500">
                    {event.area} · {event.district} district · detected {fmtTime(event.detectedAt)}
                  </p>
                </div>
                <RiskPill risk={event.risk} />
              </div>

              <dl className="mt-5 grid gap-4 grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 border-t border-stone-100 pt-4">
                <Metric label="CASES" value={String(event.cases)} />
                <Metric label="WINDOW" value={`${event.windowHours} h`} />
                <Metric label="RADIUS" value={`${event.radiusKm} km`} />
                <Metric label="SPATIAL RISK" value={`${Math.round(event.spatialRisk * 100)}%`} />
                <Metric label="WEATHER RISK" value={`${Math.round(event.weatherRisk * 100)}%`} />
                <Metric label="DIAG. CONFIDENCE" value={`${Math.round(event.diagnosticConfidence * 100)}%`} />
              </dl>

              <div className="mt-5 flex flex-wrap items-center gap-3 border-t border-stone-100 pt-4">
                <SeverityIndicator severity={event.severity} />
                <StatusBadge status="pending" size="sm" label={`${event.pendingValidation} awaiting validation`} />
                <Link
                  to="/dashboard/validation"
                  className="ml-auto inline-flex h-9 items-center gap-1.5 rounded-md bg-[#1b4d36] hover:bg-[#153e2b] px-3.5 text-xs font-bold text-white transition shadow-sm"
                >
                  Review specimens <ArrowUpRight className="size-3.5" />
                </Link>
              </div>
            </div>

            <div className="grid gap-4 lg:grid-cols-[1fr_1fr]">
              <SurveillanceMap
                className="h-[420px]"
                markers={markersFromData([event], related)}
                selectedId={event.id}
              />
              <div className="field-card bg-white overflow-hidden flex flex-col">
                <h3 className="border-b border-stone-100 px-4 py-3 text-xs font-bold uppercase tracking-wider text-stone-500">
                  RELATED OBSERVATIONS ({related.length})
                </h3>
                {related.length ? (
                  <ul className="divide-y divide-stone-100 overflow-y-auto max-h-[360px]">
                    {related.map((o) => (
                      <li key={o.id} className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-stone-50 transition">
                        <div className="min-w-0">
                          <span className="num text-[11px] text-stone-400 font-semibold">{o.id}</span>
                          <p className="truncate text-sm font-bold text-stone-900">{o.fieldName}</p>
                          <p className="text-xs text-stone-500">
                            {o.crop} · {o.village}
                          </p>
                        </div>
                        <div className="flex shrink-0 flex-col items-end gap-1.5">
                          <StatusBadge status={o.status} size="sm" />
                          <SeverityIndicator severity={o.severity} showLabel={false} />
                        </div>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <div className="p-4">
                    <EmptyState
                      title="No linked observations"
                      body="This event was raised from aggregate signals; individual specimens are still syncing."
                    />
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    )}
  </div>
);
}



function riskLevel(score) {
  if (score == null) return "low";
  if (score >= 0.85) return "critical";
  if (score >= 0.65) return "high";
  if (score >= 0.4) return "elevated";
  return "low";
}

function Metric({ label, value }) {
  return (
    <div>
      <dt className="text-[10px] font-bold uppercase tracking-wider text-stone-400">{label}</dt>
      <dd className="num text-lg font-bold text-stone-900 mt-0.5">{value}</dd>
    </div>
  );
}

function fmtTime(value) {
  return value ? new Date(value).toLocaleString() : "—";
}

function relTime(value) {
  if (!value) return "—";
  const hours = Math.max(0, Math.round((Date.now() - new Date(value).getTime()) / 36e5));
  return hours < 1 ? "now" : `${hours}h ago`;
}
