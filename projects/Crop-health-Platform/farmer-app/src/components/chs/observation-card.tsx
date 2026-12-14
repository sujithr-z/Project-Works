import { Link } from "@tanstack/react-router";
import { useState } from "react";
import { ChevronRight, MapPin, Sparkles } from "lucide-react";
import { relTime } from "@/lib/mock-data";
import { formatDiseaseName } from "@/lib/utils";
import { SeverityIndicator, StatusBadge } from "./status";

export interface ObservationCardProps {
  obs: {
    id: string;
    disease?: string;
    crop?: string;
    fieldName?: string;
    severity?: any;
    status?: any;
    submittedAt?: string;
    imageUrl?: string | null;
    [key: string]: any;
  };
}

export function ObservationCard({ obs }: ObservationCardProps) {
  const [imgError, setImgError] = useState(false);
  const formattedDisease = formatDiseaseName(obs.disease);

  return (
    <Link
      to="/app/result/$id"
      params={{ id: obs.id } as any}
      className="field-card flex items-stretch gap-3.5 p-3.5 transition-all hover:border-primary/40 hover:shadow-sm"
    >

      <div className="relative size-20 shrink-0 overflow-hidden rounded-xl border border-border bg-surface-2">
        {obs.imageUrl && !imgError ? (
          <img
            src={obs.imageUrl}
            alt={`Specimen for ${formattedDisease}`}
            loading="lazy"
            onError={() => setImgError(true)}
            className="h-full w-full object-cover"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center text-muted-foreground">
            <Sparkles className="size-6 opacity-40" />
          </div>
        )}
      </div>

      <div className="min-w-0 flex-1 flex flex-col justify-between">
        <div>
          <div className="flex items-center justify-between gap-2">
            <h3 className="truncate text-sm font-bold text-foreground leading-snug">
              {formattedDisease}
            </h3>
            <span className="num shrink-0 text-[11px] font-medium text-muted-foreground">
              {obs.submittedAt ? relTime(obs.submittedAt) : "—"}
            </span>
          </div>

          <div className="mt-1 flex flex-wrap items-center gap-x-2.5 gap-y-0.5 text-xs text-muted-foreground font-medium">
            <span className="inline-flex items-center gap-1 truncate max-w-[140px]">
              <MapPin className="size-3 shrink-0 text-primary" /> {obs.fieldName || "Field"}
            </span>
            <span>·</span>
            <span className="truncate max-w-[110px]">{obs.crop || "Crop"}</span>
          </div>
        </div>

        <div className="mt-2.5 flex flex-wrap items-center gap-2">
          <StatusBadge status={obs.status || "pending"} size="sm" />
          <SeverityIndicator severity={obs.severity || "low"} showLabel={false} />
        </div>
      </div>

      <ChevronRight className="my-auto size-4 shrink-0 text-muted-foreground/60" />
    </Link>
  );
}



