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
    <figure className={cn("relative overflow-hidden rounded-lg border border-border", className)}>
      <div className={cn("relative", zoom && "overflow-auto")}>
        <img
          src={src}
          alt={alt}
          loading="lazy"
          className={cn(
            "block w-full object-cover transition-transform duration-300",
            compact ? "aspect-[4/3]" : "aspect-[4/3]",
            zoom && "scale-150",
          )}
        />
        {overlay &&
          boxes.map((b, i) => (
            <div
              key={i}
              className="pointer-events-none absolute border-2 border-critical/90"
              style={{ left: `${b.x}%`, top: `${b.y}%`, width: `${b.w}%`, height: `${b.h}%` }}
            >
              <span className="num absolute -top-[18px] left-0 whitespace-nowrap rounded-sm bg-critical px-1 py-[1px] text-[10px] font-semibold text-destructive-foreground">
                {b.label} {Math.round(b.score * 100)}%
              </span>
            </div>
          ))}
      </div>

      <figcaption className="flex items-center justify-between gap-2 border-t border-border bg-surface px-3 py-2">
        <span className="text-[11px] text-muted-foreground">
          {boxes.length > 0
            ? `${boxes.length} AI region${boxes.length > 1 ? "s" : ""} of interest`
            : "No AI regions marked"}
        </span>
        <div className="flex items-center gap-1">
          {boxes.length > 0 && (
            <button
              onClick={() => setOverlay((v) => !v)}
              aria-pressed={overlay}
              className={cn(
                "inline-flex items-center gap-1 rounded border px-2 py-1 text-[11px] font-semibold",
                overlay
                  ? "border-primary/30 bg-primary-soft text-primary"
                  : "border-border text-muted-foreground",
              )}
            >
              <ScanSearch className="size-3.5" /> Overlay
            </button>
          )}
          <button
            onClick={() => setZoom((v) => !v)}
            aria-pressed={zoom}
            className="inline-flex items-center gap-1 rounded border border-border px-2 py-1 text-[11px] font-semibold text-muted-foreground"
          >
            <Maximize2 className="size-3.5" /> {zoom ? "Fit" : "Zoom"}
          </button>
        </div>
      </figcaption>
    </figure>
  );
}
