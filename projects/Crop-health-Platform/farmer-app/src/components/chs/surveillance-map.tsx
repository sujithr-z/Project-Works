import { useMemo } from "react";
import { cn } from "@/lib/utils";
import type { Observation, PriorityEvent, Field } from "@/lib/mock-data";

/* Simple equirectangular projection over the Kerala pilot bounding box. */
const B = { minLat: 8.1, maxLat: 12.9, minLng: 74.6, maxLng: 77.6 };
const W = 620;
const H = 900;

export function project(lat: number, lng: number) {
  const x = ((lng - B.minLng) / (B.maxLng - B.minLng)) * W;
  const y = ((B.maxLat - lat) / (B.maxLat - B.minLat)) * H;
  return { x, y };
}

// Stylised Kerala coastline / boundary path (schematic, not survey-accurate).
const KERALA =
  "M188 46 L232 30 L268 62 L288 118 L300 176 L330 214 L356 268 L392 300 L418 352 L436 404 L452 452 L470 498 L486 552 L470 604 L440 648 L404 690 L372 730 L338 772 L300 812 L262 848 L226 872 L196 852 L178 806 L166 752 L150 700 L132 648 L118 596 L106 540 L98 486 L92 430 L98 372 L112 316 L128 262 L142 208 L156 152 L170 96 Z";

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
  verified: "var(--verified)",
  pending: "var(--pending)",
  critical: "var(--critical)",
  info: "var(--info)",
  inactive: "var(--inactive)",
} as const;

export function markersFromData(
  events: PriorityEvent[],
  observations: Observation[],
  fields: Field[] = [],
): MapMarker[] {
  return [
    ...events.map<MapMarker>((e) => ({
      id: e.id,
      lat: e.lat,
      lng: e.lng,
      kind: "event",
      tone: e.risk === "critical" || e.risk === "high" ? "critical" : "pending",
      label: `${e.disease} · ${e.cases} cases`,
      radiusKm: e.radiusKm,
      pulse: e.risk === "critical",
    })),
    ...observations.map<MapMarker>((o) => ({
      id: o.id,
      lat: o.lat,
      lng: o.lng,
      kind: "observation",
      tone:
        o.status === "verified" ? "verified" : o.status === "pending" ? "pending" : "inactive",
      label: `${o.id} · ${o.disease}`,
    })),
    ...fields.map<MapMarker>((f) => ({
      id: f.id,
      lat: f.lat,
      lng: f.lng,
      kind: "field",
      tone: "info",
      label: f.name,
    })),
  ];
}

export function SurveillanceMap({
  markers,
  selectedId,
  onSelect,
  className,
  showLegend = true,
}: {
  markers: MapMarker[];
  selectedId?: string | null;
  onSelect?: (id: string) => void;
  className?: string;
  showLegend?: boolean;
}) {
  const placed = useMemo(
    () => markers.map((m) => ({ ...m, ...project(m.lat, m.lng) })),
    [markers],
  );

  return (
    <div className={cn("relative overflow-hidden rounded-lg border border-border bg-surface-2", className)}>
      <div className="grid-paper absolute inset-0 opacity-60" aria-hidden />
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="relative h-full w-full"
        role="img"
        aria-label="Kerala regional crop disease surveillance map"
      >
        <path d={KERALA} fill="var(--primary-soft)" stroke="var(--primary)" strokeWidth={1.6} opacity={0.85} />

        {placed
          .filter((m) => m.kind === "event")
          .map((m) => {
            const r = ((m.radiusKm ?? 5) / 111 / (B.maxLat - B.minLat)) * H;
            return (
              <g key={`r-${m.id}`}>
                <circle cx={m.x} cy={m.y} r={r} fill={TONE[m.tone]} opacity={0.12} />
                <circle cx={m.x} cy={m.y} r={r} fill="none" stroke={TONE[m.tone]} strokeWidth={1} strokeDasharray="4 4" opacity={0.6} />
              </g>
            );
          })}

        {placed.map((m) => {
          const active = selectedId === m.id;
          if (m.kind === "event") {
            return (
              <g
                key={m.id}
                onClick={() => onSelect?.(m.id)}
                className={onSelect ? "cursor-pointer" : undefined}
              >
                {m.pulse && (
                  <circle cx={m.x} cy={m.y} r={12} fill={TONE[m.tone]} className="pulse-ring" style={{ transformOrigin: `${m.x}px ${m.y}px` }} />
                )}
                <polygon
                  points={`${m.x},${m.y - 11} ${m.x + 10},${m.y + 7} ${m.x - 10},${m.y + 7}`}
                  fill={TONE[m.tone]}
                  stroke="var(--surface)"
                  strokeWidth={active ? 3 : 1.5}
                />
                <text x={m.x} y={m.y + 5} textAnchor="middle" fontSize={9} fontWeight={700} fill="var(--surface)">
                  !
                </text>
              </g>
            );
          }
          if (m.kind === "field") {
            return (
              <rect
                key={m.id}
                x={m.x - 5}
                y={m.y - 5}
                width={10}
                height={10}
                fill="var(--surface)"
                stroke={TONE[m.tone]}
                strokeWidth={2.4}
                onClick={() => onSelect?.(m.id)}
                className={onSelect ? "cursor-pointer" : undefined}
              />
            );
          }
          return (
            <circle
              key={m.id}
              cx={m.x}
              cy={m.y}
              r={active ? 7 : 5}
              fill={TONE[m.tone]}
              stroke="var(--surface)"
              strokeWidth={active ? 2.5 : 1.5}
              onClick={() => onSelect?.(m.id)}
              className={onSelect ? "cursor-pointer" : undefined}
            />
          );
        })}
      </svg>

      {showLegend && <MapLegend className="absolute bottom-3 left-3" />}
    </div>
  );
}

export function MapLegend({ className }: { className?: string }) {
  return (
    <div className={cn("rounded-md border border-border bg-surface/95 px-3 py-2 backdrop-blur-sm", className)}>
      <p className="mb-1.5 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
        Legend
      </p>
      <ul className="space-y-1 text-[11px]">
        <li className="flex items-center gap-2">
          <span className="inline-block size-0 border-x-[6px] border-b-[10px] border-x-transparent" style={{ borderBottomColor: "var(--critical)" }} />
          Priority event / hotspot
        </li>
        <li className="flex items-center gap-2">
          <span className="size-2.5 rounded-full" style={{ background: "var(--verified)" }} /> Verified observation
        </li>
        <li className="flex items-center gap-2">
          <span className="size-2.5 rounded-full" style={{ background: "var(--pending)" }} /> Pending validation
        </li>
        <li className="flex items-center gap-2">
          <span className="size-2.5 rounded-full" style={{ background: "var(--inactive)" }} /> Rejected / inactive
        </li>
        <li className="flex items-center gap-2">
          <span className="size-2.5 border-2" style={{ borderColor: "var(--info)", background: "var(--surface)" }} /> Registered field
        </li>
        <li className="flex items-center gap-2">
          <span className="size-2.5 rounded-full border border-dashed" style={{ borderColor: "var(--critical)" }} /> Cluster radius
        </li>
      </ul>
    </div>
  );
}
