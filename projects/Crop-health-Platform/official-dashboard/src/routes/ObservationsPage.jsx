import React, { useEffect, useState } from "react";
import { Search, Filter, ShieldCheck, Clock, Download } from "lucide-react";
import { dashboardApi } from "@/services/dashboardApi";
import { DiseaseTag, EmptyState, SeverityIndicator, StatusBadge } from "@/components/chs/status";
import { cn } from "@/lib/utils";

const STATUSES = ["All", "Pending", "Verified", "Rejected"];

export default function ObservationsPage() {
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("All");
  const [rows, setRows] = useState([]);
  const [fields, setFields] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([dashboardApi.getObservations(), dashboardApi.getFields()])
      .then(([loadedRows, loadedFields]) => {
        setRows(loadedRows);
        setFields(loadedFields);
      })
      .catch((e) => setError(e.message));
  }, []);

  const filteredRows = rows.filter(
    (o) => status === "All" || (o.expert_status || "").toLowerCase() === status.toLowerCase()
  ).filter(
    (o) => {
      const fieldName = fields.find((f) => f.id === o.field_id)?.name || o.field_id;
      return !q || `${o.id} ${o.diagnosis} ${o.crop} ${fieldName}`.toLowerCase().includes(q.toLowerCase());
    }
  );


  return (
    <div className="space-y-6 pb-12">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-black tracking-tight text-white">
            Pathology Observations Register
          </h1>
          <p className="text-xs md:text-sm text-slate-400 mt-1">
            Searchable log of all farmer crop health submissions across Kerala pilot districts.
          </p>
        </div>
        <div className="text-xs font-mono font-bold bg-slate-900 border border-slate-800 px-3.5 py-1.5 rounded-xl text-emerald-400">
          Total Records: {filteredRows.length}
        </div>
      </header>

      {/* Filter and Search Bar */}
      <div className="flex flex-wrap items-center gap-3">
        <label className="flex h-11 flex-1 min-w-[260px] items-center gap-2.5 rounded-xl border border-slate-800 bg-slate-900 px-3.5 focus-within:border-emerald-500">
          <Search className="size-4 text-slate-400" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search observation ID, disease, crop, field or village…"
            aria-label="Search observations"
            className="w-full bg-transparent text-xs text-white outline-none placeholder:text-slate-500 font-medium"
          />
        </label>

        <div className="flex items-center gap-1.5 bg-slate-900 p-1 rounded-xl border border-slate-800">
          {STATUSES.map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => setStatus(s)}
              className={cn(
                "h-9 rounded-lg px-3.5 text-xs font-bold transition",
                status === s
                  ? "bg-emerald-600 text-white shadow-md"
                  : "text-slate-400 hover:text-slate-200",
              )}
            >
              {s}
            </button>
          ))}
        </div>
      </div>

      {/* Pathology Table */}
      {error ? (
        <EmptyState title="Observations unavailable" body={error} />
      ) : filteredRows.length === 0 ? (
        <EmptyState title="No matching observations" body="No database observations match this filter." />
      ) : (
        <div className="field-card overflow-x-auto">
          <table className="w-full min-w-[860px] text-xs text-slate-300">
            <thead>
              <tr className="border-b border-slate-800 bg-slate-950 text-left text-[10px] font-bold uppercase tracking-wider text-slate-400">
                <th className="py-3 px-4">Observation ID</th>
                <th className="py-3 px-4">Detected Disease</th>
                <th className="py-3 px-4">Crop</th>
                <th className="py-3 px-4">Field &amp; Village</th>
                <th className="py-3 px-4">Severity</th>
                <th className="py-3 px-4">Confidence</th>
                <th className="py-3 px-4">Validation Status</th>
                <th className="py-3 px-4 text-right">Intake Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {filteredRows.map((o) => (
                <tr key={o.id} className="hover:bg-slate-900/50 transition">
                  <td className="num py-3 px-4 font-mono font-bold text-slate-200">{o.id}</td>
                  <td className="py-3 px-4">
                    <DiseaseTag name={o.diagnosis || "No disease detected"} code={o.diagnosis || "N/A"} />
                  </td>
                  <td className="py-3 px-4 font-semibold text-white">{o.crop}</td>
                  <td className="py-3 px-4">
                    <span className="block font-medium text-slate-200">{fields.find((f) => f.id === o.field_id)?.name || o.field_id}</span>
                  </td>
                  <td className="py-3 px-4">
                    <SeverityIndicator severity={(o.severity || "low").toLowerCase()} showLabel={false} />
                  </td>
                  <td className="num py-3 px-4 font-mono text-emerald-400 font-bold">
                    {o.confidence == null ? "—" : `${Math.round(o.confidence * 100)}%`}
                  </td>
                  <td className="py-3 px-4">
                    <StatusBadge status={(o.expert_status || "pending").toLowerCase()} size="sm" />
                  </td>
                  <td className="num py-3 px-4 text-right font-mono text-slate-400">
                    {o.submitted_at ? new Date(o.submitted_at).toLocaleString() : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
