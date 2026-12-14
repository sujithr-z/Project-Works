import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  ClipboardCheck,
  Layers,
  MapPin,
  ScanEye,
  ShieldCheck,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  relTime,
} from "@/lib/mock-data";
import { dashboardApi } from "@/services/dashboardApi";
import { SurveillanceMap, markersFromData } from "@/components/chs/surveillance-map";
import { RiskPill, StatTile, StatusBadge } from "@/components/chs/status";
import { cn, formatDiseaseName } from "@/lib/utils";

const SEV_COLOR = {
  low: "#16a34a",
  moderate: "#d97706",
  high: "#ea580c",
  severe: "#dc2626",
};

export default function OverviewPage() {
  const [observations, setObservations] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [fields, setFields] = useState([]);
  const [error, setError] = useState("");
  const [isRefreshing, setIsRefreshing] = useState(false);

  const loadAll = async () => {
    try {
      setIsRefreshing(true);
      const [loadedObservations, loadedAlerts, loadedFields] = await Promise.all([
        dashboardApi.getObservations(),
        dashboardApi.getAlerts(),
        dashboardApi.getFields(),
      ]);
      setObservations(loadedObservations);
      setAlerts(loadedAlerts);
      setFields(loadedFields);
      setError("");
    } catch (e) {
      setError(e.message);
    } finally {
      setIsRefreshing(false);
    }
  };

  useEffect(() => {
    loadAll();
    const timer = setInterval(loadAll, 20000);
    return () => clearInterval(timer);
  }, []);

  const events = alerts.map((alert) => ({
    id: alert.id,
    disease: formatDiseaseName(alert.diagnosis) || alert.event_type || "Crop health alert",
    area: alert.field_name || alert.field_id || "Field area",
    cases: alert.case_count || 0,
    risk: riskLevel(alert.risk_score),
    pendingValidation: 0,
    detectedAt: alert.detected_at,
  }));
  const queue = observations.filter((o) => o.expert_status === "pending");
  const diseaseCounts = Object.entries(observations.reduce((counts, observation) => {
    const disease = formatDiseaseName(observation.diagnosis);
    counts[disease] = (counts[disease] || 0) + 1;
    return counts;
  }, {})).map(([name, value]) => ({ name, value }));
  const severityCounts = ["Low", "Moderate", "High", "Severe"].map((name) => ({
    name,
    key: name.toLowerCase(),
    value: observations.filter((o) => o.severity === name).length,
  }));
  const liveObservations = observations.map((o) => ({
    id: o.id,
    disease: formatDiseaseName(o.diagnosis),
    crop: o.crop,
    fieldName: fields.find((f) => f.id === o.field_id)?.name || o.field_id,
    lat: o.location?.coordinates?.[1],
    lng: o.location?.coordinates?.[0],
  }));
  const liveFields = fields.map((field) => ({
    id: field.id,
    name: field.name,
    lat: field.location?.coordinates?.[1],
    lng: field.location?.coordinates?.[0],
  }));

  return (
    <div className="space-y-6 pb-12">
      {error && <p className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      {/* Header */}
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-stone-900">
            Surveillance overview
          </h1>
          <p className="text-xs md:text-sm text-stone-500 mt-1">
            Kerala pilot · live values from the surveillance API
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={loadAll}
            disabled={isRefreshing}
            className="inline-flex h-9 items-center gap-1.5 rounded-lg border border-purple-200 bg-white px-3.5 text-xs font-bold text-purple-900 shadow-sm hover:bg-purple-50 transition"
          >
            <span className={cn("size-2 rounded-full bg-emerald-500", isRefreshing && "animate-ping")} />
            {isRefreshing ? "Refreshing data…" : "Live Synced"}
          </button>
          <Link
            to="/dashboard/validation"
            className="inline-flex h-9 items-center gap-2 rounded-lg bg-[#5b21b6] hover:bg-[#4c1d95] px-4 text-xs font-semibold text-white transition shadow-sm"
          >
            <ClipboardCheck className="size-4" /> Open validation queue
          </Link>
        </div>
      </header>


      {/* Top 5 Stat Tiles */}
      <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
        <StatTile label="TOTAL OBSERVATIONS" value={observations.length} hint="From database" Icon={ScanEye} />
        <StatTile
          label="ACTIVE PRIORITY EVENTS"
          value={events.length}
          hint="Active database alerts"
          tone="critical"
          Icon={AlertTriangle}
        />
        <StatTile label="ACTIVE HOTSPOTS" value={events.length} hint="From alert pipeline" tone="pending" Icon={MapPin} />
        <StatTile
          label="PENDING VALIDATIONS"
          value={queue.length}
          hint="Awaiting expert review"
          tone="pending"
          Icon={ClipboardCheck}
        />
        <StatTile label="CONFIRMED CASES" value={observations.filter((o) => ["confirmed", "corrected"].includes(o.expert_status)).length} hint="Expert verified" tone="verified" Icon={ShieldCheck} />
      </section>

      {/* Main Grid: Regional Map + Distribution Charts */}
      <section className="grid gap-4 xl:grid-cols-[1.6fr_1fr]">
        {/* Left: Map */}
        <div className="field-card overflow-hidden bg-white">
          <div className="flex items-center justify-between border-b border-stone-100 px-4 py-3">
            <h2 className="text-xs font-bold uppercase tracking-wider text-stone-500">
              REGIONAL SURVEILLANCE MAP
            </h2>
            <Link to="/dashboard/map" className="text-xs font-semibold text-[#1b4d36] hover:underline">
              Full map view →
            </Link>
          </div>
          <SurveillanceMap
            className="h-[520px] rounded-none border-0"
            markers={markersFromData(events, liveObservations, liveFields)}
          />
        </div>

        {/* Right: Charts & Pipeline */}
        <div className="space-y-4">
          <div className="field-card p-4 bg-white">
            <h2 className="text-xs font-bold uppercase tracking-wider text-stone-500">
              DISEASE DISTRIBUTION
            </h2>
            <div className="mt-3 h-[180px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={diseaseCounts} layout="vertical" margin={{ left: 0, right: 12 }}>
                  <CartesianGrid horizontal={false} stroke="#f1f5f9" />
                  <XAxis type="number" tick={{ fontSize: 10, fill: "#64748b" }} stroke="#cbd5e1" />
                  <YAxis
                    type="category"
                    dataKey="name"
                    width={122}
                    tick={{ fontSize: 10, fill: "#334155" }}
                    stroke="#cbd5e1"
                  />
                  <Tooltip cursor={{ fill: "#f8fafc" }} />
                  <Bar dataKey="value" fill="#1b4d36" radius={[0, 3, 3, 0]} barSize={12} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="field-card p-4 bg-white">
            <h2 className="text-xs font-bold uppercase tracking-wider text-stone-500">
              SEVERITY DISTRIBUTION
            </h2>
            <div className="mt-3 h-[150px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={severityCounts}>
                  <CartesianGrid vertical={false} stroke="#f1f5f9" />
                  <XAxis dataKey="name" tick={{ fontSize: 10, fill: "#64748b" }} stroke="#cbd5e1" />
                  <YAxis tick={{ fontSize: 10, fill: "#64748b" }} stroke="#cbd5e1" />
                  <Tooltip cursor={{ fill: "#f8fafc" }} />
                  <Bar dataKey="value" radius={[3, 3, 0, 0]} barSize={34}>
                    {severityCounts.map((s) => (
                      <Cell key={s.key} fill={SEV_COLOR[s.key]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="field-card p-4 bg-white">
            <h2 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-stone-500">
              <Activity className="size-4 text-[#1b4d36]" /> Pipeline status
            </h2>
            <ul className="mt-3 space-y-2">
              {[{ stage: "Database observations", state: "operational", detail: `${observations.length} records` }, { stage: "Priority events", state: events.length ? "operational" : "degraded", detail: `${events.length} active` }, { stage: "Validation queue", state: queue.length ? "degraded" : "operational", detail: `${queue.length} pending` }].map((p) => (
                <li key={p.stage} className="flex items-center gap-2 text-xs">
                  <span
                    className={cn(
                      "size-2 rounded-full",
                      p.state === "operational" ? "bg-emerald-600" : "bg-amber-500",
                    )}
                  />
                  <span className="flex-1 font-medium text-stone-800">{p.stage}</span>
                  <span className="num text-stone-500">{p.detail}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* Recent Priority Events */}
      <section className="field-card bg-white overflow-hidden">
        <div className="flex items-center justify-between border-b border-stone-100 px-4 py-3">
          <h2 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-stone-500">
            <Layers className="size-4 text-[#1b4d36]" /> Recent priority events
          </h2>
          <Link to="/dashboard/alerts" className="text-xs font-semibold text-[#1b4d36] hover:underline">
            All events →
          </Link>
        </div>
        <ul className="divide-y divide-stone-100">
          {events.length === 0 ? (
            <li className="px-4 py-8 text-center text-sm text-stone-500">No active priority events</li>
          ) : events.map((e) => (
            <li key={e.id}>
              <Link
                to={`/dashboard/alerts?event=${e.id}`}
                className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 text-sm hover:bg-stone-50 transition"
              >
                <span className="num w-16 shrink-0 font-semibold text-stone-500">{e.id}</span>
                <span className="min-w-[180px] flex-1 font-bold text-stone-900">{e.disease}</span>
                <span className="min-w-[160px] text-stone-500">{e.area}</span>
                <span className="num w-20 text-stone-600 font-semibold">{e.cases} cases</span>
                <RiskPill risk={e.risk} />
                <StatusBadge status="pending" size="sm" label={`${e.pendingValidation} to validate`} />
                <span className="num w-20 text-right text-xs text-stone-400">
                  {relTime(e.detectedAt)}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </section>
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
