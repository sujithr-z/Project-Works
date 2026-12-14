import React, { useState, useEffect } from "react";
import { Sprout, MapPin, Activity, Droplets, Wind, Thermometer, ShieldCheck } from "lucide-react";
import { SurveillanceMap, markersFromData } from "@/components/chs/surveillance-map";
import { StatusBadge } from "@/components/chs/status";
import { cn } from "@/lib/utils";
import dashboardApi from "@/services/dashboardApi";

const STATUS = {
  healthy: "bg-emerald-950/80 text-emerald-400 border-emerald-500/30",
  watch: "bg-amber-950/80 text-amber-400 border-amber-500/30",
  affected: "bg-red-950/80 text-red-400 border-red-500/30",
};

export default function FieldsPage() {
  const [fields, setFields] = useState([]);
  const [observations, setObservations] = useState([]);
  const [events, setEvents] = useState([]);
  const [selected, setSelected] = useState(null);
  const [twin, setTwin] = useState(null);

  useEffect(() => {
    dashboardApi.getFields().then((items) => {
      const liveFields = items.map((item) => ({
        id: item.id,
        name: item.name,
        crop: item.crop_name || "Unknown crop",
        areaHa: item.area_hectares || 0,
        lat: item.location?.coordinates?.[1],
        lng: item.location?.coordinates?.[0],
      }));
      setFields(liveFields);
      setSelected((current) => current || liveFields[0]?.id || null);
    }).catch(() => setFields([]));
    dashboardApi.getObservations().then(setObservations).catch(() => setObservations([]));
    dashboardApi.getAlerts().then(setEvents).catch(() => setEvents([]));
    if (selected) dashboardApi.getDigitalTwinState(selected).then(setTwin).catch(() => setTwin(null));
  }, [selected]);

  const field = fields.find((f) => f.id === selected) || fields[0];
  const obs = observations.filter((o) => o.field_id === selected);

  return (
    <div className="space-y-6 pb-12">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-black tracking-tight text-white">
            Plots &amp; Digital Twin Surveillance
          </h1>
          <p className="text-xs md:text-sm text-slate-400 mt-1">
            Registered pilot cohort agricultural plots with real-time canopy health and spore infection index modeling.
          </p>
        </div>
      </header>

      {/* Digital Twin Real-Time Index Row */}
      <div className="grid gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
        <div className="field-card p-4 flex items-center gap-3.5">
          <div className="p-3 rounded-xl bg-emerald-900/40 text-emerald-400 border border-emerald-500/20">
            <Sprout className="size-5" />
          </div>
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Canopy Health Score</span>
            <div className="text-2xl font-black text-emerald-400 font-mono mt-0.5">
              {twin?.canopy_health_score == null ? "—" : `${twin.canopy_health_score}/100`}
            </div>
          </div>
        </div>

        <div className="field-card p-4 flex items-center gap-3.5">
          <div className="p-3 rounded-xl bg-sky-900/40 text-sky-400 border border-sky-500/20">
            <Droplets className="size-5" />
          </div>
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Leaf Wetness Duration</span>
            <div className="text-2xl font-black text-sky-400 font-mono mt-0.5">
              {twin?.leaf_wetness_duration_hours == null ? "—" : `${twin.leaf_wetness_duration_hours} hrs`}
            </div>
          </div>
        </div>

        <div className="field-card p-4 flex items-center gap-3.5">
          <div className="p-3 rounded-xl bg-amber-900/40 text-amber-400 border border-amber-500/20">
            <Activity className="size-5" />
          </div>
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Daily Infection Index</span>
            <div className="text-2xl font-black text-amber-400 font-mono mt-0.5">
              {twin?.daily_infection_index == null ? "—" : twin.daily_infection_index}
            </div>
          </div>
        </div>

        <div className="field-card p-4 flex items-center gap-3.5">
          <div className="p-3 rounded-xl bg-indigo-900/40 text-indigo-400 border border-indigo-500/20">
            <Wind className="size-5" />
          </div>
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Spore Dispersion Vector</span>
            <div className="text-lg font-black text-indigo-300 font-mono mt-0.5">
              {twin?.spore_dispersion_vector || "—"}
            </div>
          </div>
        </div>
      </div>

      {/* Main Grid: Map & Field Register */}
      <div className="grid gap-5 xl:grid-cols-[1.2fr_1fr]">
        <SurveillanceMap
          className="h-[520px]"
          markers={markersFromData(events, [], fields)}
          selectedId={selected}
          onSelect={setSelected}
        />

        <div className="space-y-4">
          {/* Field Table */}
          <div className="field-card overflow-hidden">
            <div className="border-b border-slate-800 px-4 py-3 bg-slate-900/60 font-bold text-xs uppercase tracking-wider text-slate-300">
              Registered Sector Plots
            </div>
            <table className="w-full text-xs text-slate-300">
              <thead>
                <tr className="border-b border-slate-800 bg-slate-950 text-left text-[10px] font-bold uppercase tracking-wider text-slate-400">
                  <th className="py-2.5 px-3">Field</th>
                  <th className="py-2.5 px-3">Crop</th>
                  <th className="py-2.5 px-3">Area</th>
                  <th className="py-2.5 px-3">Health Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {fields.map((f) => (
                  <tr
                    key={f.id}
                    onClick={() => setSelected(f.id)}
                    className={cn(
                      "cursor-pointer hover:bg-slate-900/60 transition",
                      selected === f.id && "bg-emerald-950/40 border-l-2 border-emerald-400",
                    )}
                  >
                    <td className="py-2.5 px-3">
                      <span className="block font-bold text-white">{f.name}</span>
                      <span className="text-[10px] text-slate-400">{f.village}</span>
                    </td>
                    <td className="py-2.5 px-3 font-medium text-slate-300">{f.crop}</td>
                    <td className="num py-2.5 px-3 font-mono">{f.areaHa} ha</td>
                    <td className="py-2.5 px-3">
                      <span className={cn("rounded-full border px-2.5 py-0.5 text-[10px] font-bold uppercase", STATUS[f.status])}>
                        {f.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Selected Field Observation Timeline */}
          {field && (
            <div className="field-card p-4 space-y-3">
              <div className="flex items-center justify-between border-b border-slate-800 pb-2">
                <h2 className="text-xs font-bold uppercase tracking-wider text-slate-200">
                  {field.name} — Pathology History
                </h2>
                <span className="text-[10px] font-mono text-emerald-400">{field.id}</span>
              </div>
              <ol className="space-y-3 border-l-2 border-slate-800 pl-4 py-1">
                {obs.length ? (
                  obs.map((o) => (
                    <li key={o.id} className="relative">
                      <span className="absolute -left-[21px] top-1.5 size-2 rounded-full bg-emerald-400" />
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-bold text-white">{o.disease}</span>
                        <span className="num text-[11px] font-mono text-slate-400">
                          {o.submitted_at ? new Date(o.submitted_at).toLocaleString() : "—"}
                        </span>
                      </div>
                      <div className="mt-1 flex items-center gap-2">
                        <StatusBadge status={o.status} size="sm" />
                        <span className="num text-[10px] font-mono text-slate-400">
                          Conf: {Math.round(o.confidence * 100)}%
                        </span>
                      </div>
                    </li>
                  ))
                ) : (
                  <li className="text-xs text-slate-500 py-2">No past diseases logged for this field.</li>
                )}
              </ol>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
