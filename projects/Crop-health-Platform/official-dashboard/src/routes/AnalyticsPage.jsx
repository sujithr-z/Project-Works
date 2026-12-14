import React, { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { StatTile } from "@/components/chs/status";
import { dashboardApi } from "@/services/dashboardApi";

const SEV_COLOR = {
  low: "#10b981",
  moderate: "#f59e0b",
  high: "#f97316",
  severe: "#ef4444",
};

export default function AnalyticsPage() {
  const [observations, setObservations] = useState([]);

  useEffect(() => {
    dashboardApi.getObservations().then(setObservations).catch(() => setObservations([]));
  }, []);

  const diseases = Object.entries(observations.reduce((counts, observation) => {
    const name = normalizeDisease(observation.diagnosis);
    counts[name] = (counts[name] || 0) + 1;
    return counts;
  }, {})).map(([name, value]) => ({ name, value }));
  const severities = ["Low", "Moderate", "High", "Severe"].map((name) => ({ name, key: name.toLowerCase(), value: observations.filter((o) => o.severity === name).length }));
  const confirmed = observations.filter((o) => ["confirmed", "corrected"].includes(o.expert_status)).length;
  const trend = [{ day: "Current", observations: observations.length, confirmed }];

  return (
    <div className="space-y-6 pb-12">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-black tracking-tight text-white">
            Surveillance Analytics &amp; Epidemiology
          </h1>
          <p className="text-xs md:text-sm text-slate-400 mt-1">
            Rolling 14-day regional disease propagation velocity and validation performance metrics.
          </p>
        </div>
      </header>

      {/* Top 4 KPI Tiles */}
      <section className="grid gap-3.5 sm:grid-cols-2 xl:grid-cols-4">
        <StatTile label="OBSERVATIONS" value={observations.length} hint="From database" tone="neutral" />
        <StatTile label="CONFIRMATION RATE" value={observations.length ? `${Math.round((confirmed / observations.length) * 100)}%` : "0%"} hint="Expert-confirmed" tone="verified" />
        <StatTile label="PENDING REVIEW" value={observations.filter((o) => o.expert_status === "pending").length} hint="Awaiting expert review" tone="pending" />
        <StatTile label="ADVISORY DELIVERY" value="NOT AVAILABLE" hint="No delivery aggregate API" tone="info" />
      </section>

      {/* Main AreaChart */}
      <div className="field-card p-5 space-y-3">
        <div className="flex justify-between items-center border-b border-slate-800 pb-3">
          <h2 className="text-xs font-bold uppercase tracking-wider text-slate-200">
            Observation Volume vs Expert Confirmed Outbreaks (14-Day Trajectory)
          </h2>
          <span className="text-[10px] font-mono text-emerald-400 bg-emerald-950 px-2.5 py-0.5 rounded border border-emerald-500/30">
            Daily Ingest Sync
          </span>
        </div>
        <div className="h-[300px]">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={trend}>
              <CartesianGrid vertical={false} stroke="#1e293b" />
              <XAxis dataKey="day" tick={{ fontSize: 11, fill: "#94a3b8" }} stroke="#334155" />
              <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} stroke="#334155" />
              <Tooltip
                contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", color: "#f8fafc", fontSize: 12 }}
              />
              <Legend wrapperStyle={{ fontSize: 12, color: "#94a3b8" }} />
              <Area
                type="monotone"
                dataKey="observations"
                name="Total Submissions"
                stroke="#10b981"
                fill="#10b981"
                fillOpacity={0.2}
                strokeWidth={2}
              />
              <Area
                type="monotone"
                dataKey="confirmed"
                name="Confirmed Diseases"
                stroke="#ef4444"
                fill="#ef4444"
                fillOpacity={0.2}
                strokeWidth={2}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Bottom 2-Chart Grid */}
      <div className="grid gap-5 lg:grid-cols-2">
        <div className="field-card p-5 space-y-3">
          <h2 className="text-xs font-bold uppercase tracking-wider text-slate-200 border-b border-slate-800 pb-2.5">
            Pathogen Species Breakdown
          </h2>
          <div className="h-[240px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={diseases} layout="vertical" margin={{ left: 8 }}>
                <CartesianGrid horizontal={false} stroke="#1e293b" />
                <XAxis type="number" tick={{ fontSize: 11, fill: "#94a3b8" }} stroke="#334155" />
                <YAxis type="category" dataKey="name" width={135} tick={{ fontSize: 11, fill: "#cbd5e1" }} stroke="#334155" />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", color: "#f8fafc", fontSize: 12 }}
                />
                <Bar dataKey="value" fill="#10b981" radius={[0, 4, 4, 0]} barSize={16} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="field-card p-5 space-y-3">
          <h2 className="text-xs font-bold uppercase tracking-wider text-slate-200 border-b border-slate-800 pb-2.5">
            Severity Distribution
          </h2>
          <div className="h-[240px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={severities}>
                <CartesianGrid vertical={false} stroke="#1e293b" />
                <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#94a3b8" }} stroke="#334155" />
                <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} stroke="#334155" />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", color: "#f8fafc", fontSize: 12 }}
                />
                <Bar dataKey="value" radius={[4, 4, 0, 0]} barSize={44}>
                  {severities.map((s) => (
                    <Cell key={s.key} fill={SEV_COLOR[s.key] || "#10b981"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}

function normalizeDisease(value) {
  if (!value) return "No disease detected";
  return value.replace(/___/g, " - ").replace(/_/g, " ").replace(/\s+/g, " ").trim();
}
