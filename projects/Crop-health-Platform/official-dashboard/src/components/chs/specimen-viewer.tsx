import { useState } from "react";
import { Maximize2, ScanSearch } from "lucide-react";
import { cn } from "@/lib/utils";

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
  label: string;
  score: number;
}

/** Specimen image viewer with optional AI bounding-box overlay. */
export function SpecimenViewer({
  src,
  alt,
  boxes = [],
  className,
  defaultOverlay = true,
  compact,
}: {
  src: string;
  alt: string;
  boxes?: Box[];
  className?: string;
  defaultOverlay?: boolean;
  compact?: boolean;
}) {
  const [overlay, setOverlay] = useState(defaultOverlay);
  const [zoom, setZoom] = useState(false);

  return (
    <figure className={cn("relative overflow-hidden rounded-xl border border-slate-800 bg-slate-950", className)}>
      <div className={cn("relative overflow-hidden", zoom && "overflow-auto")}>
        <img
          src={src}
          alt={alt}
          loading="lazy"
          onError={(e: any) => {
            e.target.onerror = null;
            e.target.src = "https://images.unsplash.com/photo-1592417817098-8f3d6eb22509?w=600&auto=format&fit=crop&q=80";
          }}
          className={cn(
            "block w-full object-cover transition-transform duration-300 aspect-[4/3]",
            zoom && "scale-150",
          )}
        />
        {overlay &&
          boxes.map((b, i) => (
            <div
              key={i}
              className="pointer-events-none absolute border-2 border-red-500 shadow-md"
              style={{ left: `${b.x}%`, top: `${b.y}%`, width: `${b.w}%`, height: `${b.h}%` }}
            >
              <span className="num absolute -top-[20px] left-0 whitespace-nowrap rounded bg-red-600 px-1.5 py-[1px] text-[10px] font-bold text-white shadow">
                {b.label} {Math.round(b.score * 100)}%
              </span>
            </div>
          ))}
      </div>

      <figcaption className="flex items-center justify-between gap-2 border-t border-slate-800 bg-slate-900/90 px-4 py-2.5">
        <span className="text-[11px] font-mono text-slate-400">
          {boxes.length > 0
            ? `${boxes.length} AI region${boxes.length > 1 ? "s" : ""} of pathology interest`
            : "No AI anomaly regions marked"}
        </span>
        <div className="flex items-center gap-1.5">
          {boxes.length > 0 && (
            <button
              type="button"
              onClick={() => setOverlay((v) => !v)}
              aria-pressed={overlay}
              className={cn(
                "inline-flex items-center gap-1 rounded-md border px-2.5 py-1 text-[11px] font-semibold transition",
                overlay
                  ? "border-emerald-500/40 bg-emerald-950/80 text-emerald-400"
                  : "border-slate-700 bg-slate-800 text-slate-400",
              )}
            >
              <ScanSearch className="size-3.5" /> Overlay
            </button>
          )}
          <button
            type="button"
            onClick={() => setZoom((v) => !v)}
            aria-pressed={zoom}
            className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-800 hover:bg-slate-700 px-2.5 py-1 text-[11px] font-semibold text-slate-300 transition"
          >
            <Maximize2 className="size-3.5" /> {zoom ? "Fit" : "Zoom"}
          </button>
        </div>
      </figcaption>
    </figure>
  );
}
