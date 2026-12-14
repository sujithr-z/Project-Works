import React, { useState, useEffect } from "react";
import { Filter, ChevronDown, RefreshCw } from "lucide-react";
import { SurveillanceMap, markersFromData } from "@/components/chs/surveillance-map";
import { RiskPill, SeverityIndicator, StatusBadge } from "@/components/chs/status";
import { dashboardApi } from "@/services/dashboardApi";
import { cn, formatDiseaseName } from "@/lib/utils";

export default function SurveillanceMapPage() {
  const [events, setEvents] = useState([]);
  const [observations, setObservations] = useState([]);
  const [fields, setFields] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [selectedEventId, setSelectedEventId] = useState(null);
  const [diseaseFilter, setDiseaseFilter] = useState("All");
  const [cropFilter, setCropFilter] = useState("All");
  const [severityFilter, setSeverityFilter] = useState("All");
  const [riskFilter, setRiskFilter] = useState("All");
  const [windowFilter, setWindowFilter] = useState("72 h");

  const loadLiveData = async () => {
    setIsLoading(true);
    try {
      const [apiAlerts, apiObs, apiFields] = await Promise.allSettled([
        dashboardApi.getAlerts(),
        dashboardApi.getObservations(),
        dashboardApi.getFields(),
      ]);

      if (apiAlerts.status === "fulfilled") {
        const mappedEvents = apiAlerts.value.map((a) => ({
          id: a.id || a.alert_id,
          disease: formatDiseaseName(a.disease || a.title || a.diagnosis) || "Surveillance Alert",
          crop: a.crop || "Unknown crop",
          risk: (a.status || "active").toLowerCase(),
          cases: a.case_count,
          radiusKm: a.radius_km,
          lat: a.location?.coordinates?.[1],
          lng: a.location?.coordinates?.[0],
          type: a.event_type,
          area: a.field_name || a.field_id || "Unknown field",
          spatialRisk: a.spatial_score,
          weatherRisk: a.weather_score,
          diagnosticConfidence: a.confidence_score,
          windowHours: a.window_days * 24,
          severity: (a.severity || "low").toLowerCase(),
          pendingValidation: 0,
        }));
        setEvents(mappedEvents);
        if (!selectedEventId && mappedEvents[0]) {
          setSelectedEventId(mappedEvents[0].id);
        }
      }

      if (apiObs.status === "fulfilled") {
        const mappedObs = apiObs.value.map((o) => ({
          id: o.observation_id || o.id,
          eventId: null,
          fieldName: o.field_name || o.field_id,
          disease: formatDiseaseName(o.diagnosis || o.disease),
          crop: o.crop_type || o.crop || "Crop",
          severity: o.severity || "low",
          status: o.expert_status === "validated" || o.expert_status === "confirmed" ? "verified" : "pending",
          lat: o.location?.coordinates?.[1],
          lng: o.location?.coordinates?.[0],
          confidence: o.confidence,
          submittedAt: o.submitted_at || o.created_at,
        }));
        setObservations(mappedObs);
      }

      if (apiFields.status === "fulfilled") {
        setFields(apiFields.value.map((field) => ({
          id: field.id,
          name: field.name,
          lat: field.location?.coordinates?.[1],
          lng: field.location?.coordinates?.[0],
        })));
      }
    } catch (e) {
      console.warn("Unable to load live map data:", e);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadLiveData();
    const timer = setInterval(loadLiveData, 20000);
    return () => clearInterval(timer);
  }, []);

  const uniqueDiseases = Array.from(new Set(observations.map((o) => o.disease).filter(Boolean)));
  const uniqueCrops = Array.from(new Set(observations.map((o) => o.crop).filter(Boolean)));

  const filteredEvents = events.filter((e) => {
    if (diseaseFilter !== "All" && e.disease !== diseaseFilter) return false;
    if (cropFilter !== "All" && e.crop !== cropFilter) return false;
    if (severityFilter !== "All" && e.severity !== severityFilter) return false;
    if (riskFilter !== "All" && e.risk !== riskFilter.toLowerCase()) return false;
    return true;
  });

  const filteredObs = observations.filter((o) => {
    if (diseaseFilter !== "All" && o.disease !== diseaseFilter) return false;
    if (cropFilter !== "All" && o.crop !== cropFilter) return false;
    if (severityFilter !== "All" && o.severity !== severityFilter) return false;
    return true;
  });

  const event = filteredEvents.find((e) => e.id === selectedEventId) || filteredEvents[0];
  const relatedObs = filteredObs.filter((o) => o.eventId === event?.id || !o.eventId);

  return (
    <div className="space-y-4 pb-12">
      {/* Header */}
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-stone-900">Surveillance map</h1>
          <p className="text-sm text-stone-500 mt-0.5">
            <span className="num font-semibold">{filteredObs.length}</span> observations ·{" "}
            <span className="num font-semibold">{filteredEvents.length}</span> clusters in view
          </p>
        </div>
        <button
          type="button"
          onClick={loadLiveData}
          disabled={isLoading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-purple-200 bg-white px-3 py-1.5 text-xs font-bold text-purple-900 shadow-sm hover:bg-purple-50 transition"
        >
          <RefreshCw className={cn("size-3.5", isLoading && "animate-spin text-purple-600")} />
          {isLoading ? "Syncing…" : "Refresh"}
        </button>
      </header>

      {/* Filter Control Bar */}
      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-stone-200 bg-white p-2 text-xs shadow-sm">
        <Filter className="size-4 text-purple-500 ml-1 shrink-0" />
        
        <div className="flex items-center gap-1 border-r border-stone-200 pr-2">
          <span className="text-[10px] font-bold uppercase tracking-wider text-stone-400">DISEASE</span>
          <select
            value={diseaseFilter}
            onChange={(e) => setDiseaseFilter(e.target.value)}
            className="bg-transparent font-bold text-stone-800 outline-none cursor-pointer py-1"
          >
            <option>All</option>
            {uniqueDiseases.map((d) => (
              <option key={d}>{d}</option>
            ))}
          </select>
        </div>

        <div className="flex items-center gap-1 border-r border-stone-200 pr-2">
          <span className="text-[10px] font-bold uppercase tracking-wider text-stone-400">CROP</span>
          <select
            value={cropFilter}
            onChange={(e) => setCropFilter(e.target.value)}
            className="bg-transparent font-bold text-stone-800 outline-none cursor-pointer py-1"
          >
            <option>All</option>
            {uniqueCrops.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </div>


        <div className="flex items-center gap-1 border-r border-stone-200 pr-2">
          <span className="text-[10px] font-bold uppercase tracking-wider text-stone-400">SEVERITY</span>
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="bg-transparent font-bold text-stone-800 outline-none cursor-pointer py-1"
          >
            <option>All</option>
            <option>Low</option>
            <option>Moderate</option>
            <option>High</option>
            <option>Severe</option>
          </select>
        </div>

        <div className="flex items-center gap-1 border-r border-stone-200 pr-2">
          <span className="text-[10px] font-bold uppercase tracking-wider text-stone-400">RISK</span>
          <select
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="bg-transparent font-bold text-stone-800 outline-none cursor-pointer py-1"
          >
            <option>All</option>
            <option>Critical</option>
            <option>High</option>
            <option>Elevated</option>
          </select>
        </div>

        <div className="flex items-center gap-1">
          <span className="text-[10px] font-bold uppercase tracking-wider text-stone-400">WINDOW</span>
          <select
            value={windowFilter}
            onChange={(e) => setWindowFilter(e.target.value)}
            className="bg-transparent font-bold text-stone-800 outline-none cursor-pointer py-1"
          >
            <option>24 h</option>
            <option>72 h</option>
            <option>7 d</option>
            <option>14 d</option>
          </select>
        </div>
      </div>

      {/* Main Grid: Map & Event Drill-down Detail */}
      <div className="grid gap-4 xl:grid-cols-[1.5fr_1fr]">
        <div className="field-card p-2 bg-white">
          <SurveillanceMap
            className="h-[640px] w-full"
            markers={markersFromData(events, observations, fields)}
            selectedId={selectedEventId}
            onSelect={setSelectedEventId}
          />
        </div>

        {/* Right Event Detail Card */}
        <div className="space-y-4">
          {event && (
            <div className="field-card p-5 bg-white space-y-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <span className="num text-xs font-semibold text-stone-400">{event.id}</span>
                  <h2 className="text-xl font-bold text-stone-900 mt-0.5">{event.disease}</h2>
                  <p className="text-xs text-stone-500 mt-0.5">
                    {event.type} · {event.area}
                  </p>
                </div>
                <RiskPill risk={event.risk} />
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs border-y border-stone-100 py-3">
                <div>
                  <dt className="text-[10px] uppercase font-bold text-stone-400">CASE COUNT</dt>
                  <dd className="num font-bold text-stone-900 text-sm mt-0.5">{event.cases}</dd>
                </div>
                <div>
                  <dt className="text-[10px] uppercase font-bold text-stone-400">DETECTION WINDOW</dt>
                  <dd className="num font-bold text-stone-900 text-sm mt-0.5">{event.windowHours} h</dd>
                </div>
                <div>
                  <dt className="text-[10px] uppercase font-bold text-stone-400">SPATIAL RADIUS</dt>
                  <dd className="num font-bold text-stone-900 text-sm mt-0.5">{event.radiusKm} km</dd>
                </div>
                <div>
                  <dt className="text-[10px] uppercase font-bold text-stone-400">CROP</dt>
                  <dd className="font-bold text-stone-900 text-sm mt-0.5">{event.crop}</dd>
                </div>
              </div>

              {/* Progress Bars */}
              <div className="space-y-3">
                <div>
                  <div className="flex justify-between text-xs font-medium text-stone-600 mb-1">
                    <span>Spatial risk</span>
                    <span className="num font-bold">{Math.round(event.spatialRisk * 100)}%</span>
                  </div>
                  <div className="h-1.5 w-full bg-stone-100 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-red-600 rounded-full"
                      style={{ width: `${Math.round(event.spatialRisk * 100)}%` }}
                    />
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-xs font-medium text-stone-600 mb-1">
                    <span>Weather risk</span>
                    <span className="num font-bold">{Math.round(event.weatherRisk * 100)}%</span>
                  </div>
                  <div className="h-1.5 w-full bg-stone-100 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-red-600 rounded-full"
                      style={{ width: `${Math.round(event.weatherRisk * 100)}%` }}
                    />
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-xs font-medium text-stone-600 mb-1">
                    <span>Diagnostic confidence</span>
                    <span className="num font-bold">{Math.round(event.diagnosticConfidence * 100)}%</span>
                  </div>
                  <div className="h-1.5 w-full bg-stone-100 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-red-600 rounded-full"
                      style={{ width: `${Math.round(event.diagnosticConfidence * 100)}%` }}
                    />
                  </div>
                </div>
              </div>

              <div className="flex items-center justify-between border-t border-stone-100 pt-3">
                <SeverityIndicator severity={event.severity} />
                <StatusBadge status="pending" size="sm" label={`${event.pendingValidation} pending`} />
              </div>
            </div>
          )}

          {/* Related Observations below */}
          <div className="field-card bg-white overflow-hidden">
            <h3 className="border-b border-stone-100 px-4 py-2.5 text-xs font-bold uppercase tracking-wider text-stone-400">
              RELATED OBSERVATIONS
            </h3>
            <ul className="divide-y divide-stone-100">
              {relatedObs.length > 0 ? (
                relatedObs.map((o) => (
                  <li key={o.id} className="flex items-center justify-between px-4 py-3 hover:bg-stone-50 transition">
                    <div>
                      <span className="num text-[11px] text-stone-400 font-semibold">{o.id}</span>
                      <p className="text-xs font-bold text-stone-900">{o.fieldName}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <SeverityIndicator severity={o.severity} showLabel={false} />
                      <span className="num text-[11px] text-stone-400">1 d ago</span>
                    </div>
                  </li>
                ))
              ) : (
                <li className="p-4 text-center text-xs text-stone-400">
                  Select a hotspot cluster marker on the map to inspect related observations.
                </li>
              )}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
