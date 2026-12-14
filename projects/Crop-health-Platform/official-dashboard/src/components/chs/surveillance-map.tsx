import { useEffect, useRef } from "react";
import { cn } from "@/lib/utils";
import type { Observation, PriorityEvent, Field } from "@/lib/mock-data";

export interface MapMarker {
  id: string;
  lat: number;
  lng: number;
  kind: "observation" | "event" | "field";
  tone: "verified" | "pending" | "critical" | "info" | "inactive";
  label: string;
  radiusKm?: number;
  pulse?: boolean;
}

const TONE = {
  verified: "#16a34a",
  pending: "#d97706",
  critical: "#dc2626",
  info: "#0284c7",
  inactive: "#94a3b8",
} as const;

export function markersFromData(
  events: PriorityEvent[] = [],
  observations: Observation[] = [],
  fields: Field[] = [],
): MapMarker[] {
  return [
    ...events.map<MapMarker>((e) => ({
      id: e.id,
      lat: e.lat,
      lng: e.lng,
      kind: "event",
      tone: e.risk === "critical" || e.risk === "high" ? "critical" : "pending",
      label: `${e.disease} · ${e.cases} cases (Risk: ${e.risk})`,
      radiusKm: e.radiusKm || 15,
      pulse: e.risk === "critical",
    })),
    ...observations.map<MapMarker>((o) => ({
      id: o.id,
      lat: o.lat,
      lng: o.lng,
      kind: "observation",
      tone:
        o.status === "verified" ? "verified" : o.status === "pending" ? "pending" : "inactive",
      label: `${o.id} · ${o.disease} (${o.severity})`,
    })),
    ...fields.map<MapMarker>((f) => ({
      id: f.id,
      lat: f.lat,
      lng: f.lng,
      kind: "field",
      tone: "info",
      label: `Field: ${f.name} · ${f.crop}`,
    })),
  ];
}

export function SurveillanceMap({
  markers = [],
  selectedId,
  onSelect,
  className,
  showLegend = true,
}: {
  markers?: MapMarker[];
  selectedId?: string | null;
  onSelect?: (id: string) => void;
  className?: string;
  showLegend?: boolean;
}) {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<any>(null);
  const layerGroupRef = useRef<any>(null);

  useEffect(() => {
    if (!mapContainerRef.current) return;
    const L = (window as any).L;
    if (!L) return;

    if (!mapInstanceRef.current) {
      const map = L.map(mapContainerRef.current, {
        center: [9.9312, 76.2673], // Kerala center
        zoom: 8,
        zoomControl: true,
      });

      L.tileLayer("https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; CARTO',
        maxZoom: 19,
      }).addTo(map);

      layerGroupRef.current = L.layerGroup().addTo(map);
      mapInstanceRef.current = map;
    }

    const map = mapInstanceRef.current;
    const layerGroup = layerGroupRef.current;
    layerGroup.clearLayers();

    const boundsPoints: [number, number][] = [];

    // Render Markers, Clusters & Popups
    markers.forEach((m) => {
      if (typeof m.lat !== "number" || typeof m.lng !== "number") return;
      boundsPoints.push([m.lat, m.lng]);

      const isSelected = selectedId === m.id;
      const color = TONE[m.tone] || "#16a34a";

      if (m.kind === "event") {
        // PostGIS Hotspot cluster circle with real metric radius
        const radiusMeters = (m.radiusKm ?? 15) * 1000;
        const circle = L.circle([m.lat, m.lng], {
          radius: radiusMeters,
          color: color,
          fillColor: color,
          fillOpacity: 0.18,
          weight: isSelected ? 3 : 1.5,
          dashArray: "6, 6",
        });

        circle.bindPopup(`
          <div style="font-family: sans-serif; min-width: 180px;">
            <b style="color: ${color}; font-size: 13px;">🚨 SURVEILLANCE HOTSPOT</b><br/>
            <hr style="margin: 4px 0; border: 0; border-top: 1px solid #e2e8f0;"/>
            <b>${m.label}</b><br/>
            <span style="font-size: 11px; color: #64748b;">Radius: ${(radiusMeters / 1000).toFixed(1)} km</span><br/>
            <span style="font-size: 11px; color: #64748b;">GPS: ${m.lat.toFixed(4)}, ${m.lng.toFixed(4)}</span>
          </div>
        `);
        circle.on("click", () => onSelect?.(m.id));
        layerGroup.addLayer(circle);

        // Center warning icon marker
        const centerMarker = L.circleMarker([m.lat, m.lng], {
          radius: isSelected ? 9 : 7,
          fillColor: color,
          color: "#ffffff",
          weight: 2,
          fillOpacity: 1,
        });
        centerMarker.bindPopup(`<b>${m.label}</b>`);
        centerMarker.on("click", () => onSelect?.(m.id));
        layerGroup.addLayer(centerMarker);

      } else if (m.kind === "field") {
        const fieldMarker = L.circleMarker([m.lat, m.lng], {
          radius: isSelected ? 8 : 6,
          fillColor: "#ffffff",
          color: color,
          weight: 3,
          fillOpacity: 1,
        });

        fieldMarker.bindPopup(`
          <div style="font-family: sans-serif;">
            <b style="color: #0284c7;">🌾 ${m.label}</b><br/>
            <span style="font-size: 11px; color: #64748b;">Location: ${m.lat.toFixed(4)}, ${m.lng.toFixed(4)}</span>
          </div>
        `);
        fieldMarker.on("click", () => onSelect?.(m.id));
        layerGroup.addLayer(fieldMarker);

      } else {
        // Individual observation
        const obsMarker = L.circleMarker([m.lat, m.lng], {
          radius: isSelected ? 8 : 5.5,
          fillColor: color,
          color: "#ffffff",
          weight: isSelected ? 2.5 : 1.5,
          fillOpacity: 0.9,
        });

        obsMarker.bindPopup(`
          <div style="font-family: sans-serif; min-width: 150px;">
            <b style="font-size: 12px; color: #0f172a;">${m.label}</b><br/>
            <span style="font-size: 11px; color: #64748b;">Coordinates: ${m.lat.toFixed(4)}, ${m.lng.toFixed(4)}</span>
          </div>
        `);
        obsMarker.on("click", () => onSelect?.(m.id));
        layerGroup.addLayer(obsMarker);
      }
    });

    if (boundsPoints.length > 0 && !selectedId) {
      try {
        map.fitBounds(boundsPoints, { padding: [40, 40], maxZoom: 13 });
      } catch (e) {
        // ignore bounds fit error
      }
    }
  }, [markers, selectedId, onSelect]);

  return (
    <div className={cn("relative overflow-hidden rounded-xl border border-stone-200 bg-stone-50 min-h-[500px]", className)}>
      <div ref={mapContainerRef} className="w-full h-full min-h-[500px]" />
      {showLegend && <MapLegend className="absolute bottom-4 left-4 z-[1000]" />}
    </div>
  );
}

export function MapLegend({ className }: { className?: string }) {
  return (
    <div className={cn("rounded-lg border border-stone-200 bg-white/95 px-3.5 py-2.5 backdrop-blur-sm shadow-md", className)}>
      <p className="mb-1.5 text-[10px] font-bold uppercase tracking-wider text-stone-500">
        GIS MAP LAYERS
      </p>
      <ul className="space-y-1.5 text-[11px] text-stone-700 font-medium">
        <li className="flex items-center gap-2">
          <span className="size-3 rounded-full bg-red-600/30 border border-red-600" />
          Priority Hotspot Cluster (DBSCAN 15km)
        </li>
        <li className="flex items-center gap-2">
          <span className="size-2.5 rounded-full bg-emerald-600" /> Verified Observation
        </li>
        <li className="flex items-center gap-2">
          <span className="size-2.5 rounded-full bg-amber-500" /> Pending Review
        </li>
        <li className="flex items-center gap-2">
          <span className="size-2.5 rounded-full bg-stone-400" /> Inactive / Unconfirmed
        </li>
        <li className="flex items-center gap-2">
          <span className="size-2.5 rounded-full border-2 border-sky-600 bg-white" /> Registered Field
        </li>
      </ul>
    </div>
  );
}
