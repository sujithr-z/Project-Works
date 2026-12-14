import React, { type ReactNode } from "react";
import {
  AlertTriangle,
  BadgeCheck,
  Ban,
  CircleDashed,
  CloudOff,
  Loader2,
  Check,
  CloudUpload,
  RefreshCw,
  Info,
} from "lucide-react";
import { cn, formatDiseaseName } from "@/lib/utils";
import type { RiskLevel, Severity, SyncState, ValidationStatus } from "@/lib/mock-data";

/* ---------------- Validation status badge ---------------- */

const STATUS_MAP: Record<
  ValidationStatus | "alert" | "priority",
  { label: string; cls: string; Icon: typeof Check }
> = {
  pending: {
    label: "Pending expert validation",
    cls: "bg-amber-50 text-amber-700 border-amber-200",
    Icon: CircleDashed,
  },
  verified: {
    label: "Expert verified",
    cls: "bg-emerald-50 text-emerald-700 border-emerald-200",
    Icon: BadgeCheck,
  },
  corrected: {
    label: "Corrected by expert",
    cls: "bg-sky-50 text-sky-700 border-sky-200",
    Icon: RefreshCw,
  },
  rejected: {
    label: "Rejected by expert",
    cls: "bg-stone-100 text-stone-600 border-stone-200",
    Icon: Ban,
  },
  alert: {
    label: "Alert",
    cls: "bg-amber-50 text-amber-700 border-amber-200",
    Icon: AlertTriangle,
  },
  priority: {
    label: "High priority",
    cls: "bg-red-50 text-red-700 border-red-200",
    Icon: AlertTriangle,
  },
};

export function StatusBadge({
  status,
  label,
  size = "md",
}: {
  status: ValidationStatus | "alert" | "priority";
  label?: string;
  size?: "sm" | "md";
}) {
  const s = STATUS_MAP[status] || STATUS_MAP.pending;
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border font-medium",
        s.cls,
        size === "sm" ? "px-2.5 py-0.5 text-[11px]" : "px-3 py-1 text-xs",
      )}
    >
      <s.Icon className={size === "sm" ? "size-3" : "size-3.5"} strokeWidth={2.2} />
      {label ?? s.label}
    </span>
  );
}

/* ---------------- Severity ---------------- */

const SEV: Record<Severity, { label: string; color: string; bars: number }> = {
  low: { label: "Low", color: "bg-emerald-600", bars: 1 },
  moderate: { label: "Moderate", color: "bg-amber-500", bars: 2 },
  high: { label: "High", color: "bg-orange-500", bars: 3 },
  severe: { label: "Severe", color: "bg-red-600", bars: 4 },
};

export function SeverityIndicator({
  severity,
  showLabel = true,
  className,
}: {
  severity: Severity;
  showLabel?: boolean;
  className?: string;
}) {
  const s = SEV[severity] || SEV.low;
  return (
    <span className={cn("inline-flex items-center gap-2", className)}>
      <span className="flex items-end gap-[3px]" aria-hidden>
        {[1, 2, 3, 4].map((i) => (
          <span
            key={i}
            className={cn(
              "w-[4px] rounded-[1px]",
              i <= s.bars ? s.color : "bg-stone-200",
              i === 1 && "h-2",
              i === 2 && "h-3",
              i === 3 && "h-4",
              i === 4 && "h-5",
            )}
          />
        ))}
      </span>
      {showLabel && (
        <span className="text-xs font-semibold text-stone-800">{s.label} severity</span>
      )}
      <span className="sr-only">{s.label} severity</span>
    </span>
  );
}

/* ---------------- Disease tag ---------------- */

export function DiseaseTag({ name, code }: { name: string; code?: string }) {
  const formatted = formatDiseaseName(name);
  const none = formatted.toLowerCase().startsWith("no disease");
  const showCode = code && code.trim() !== "" && code !== name && code !== formatted && !none && code !== "N/A";

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-bold leading-tight",
        none
          ? "border-emerald-200 bg-emerald-50 text-emerald-800"
          : "border-stone-200 bg-stone-100 text-stone-800",
      )}
    >
      {showCode && <span className="num text-[10px] font-bold text-stone-500 uppercase">{code}</span>}
      <span className="truncate max-w-[200px]">{formatted}</span>
    </span>
  );
}


/* ---------------- Confidence ---------------- */

export function ConfidenceMeter({ value, compact }: { value: number; compact?: boolean }) {
  const pct = Math.round(value <= 1.0 ? value * 100 : value);
  return (
    <div className={cn("w-full", compact && "max-w-[140px]")}>
      <div className="flex items-baseline justify-between">
        <span className="text-[11px] font-bold uppercase tracking-wider text-stone-500">
          AI CONFIDENCE
        </span>
        <span className="num text-sm font-bold text-stone-800">{pct}%</span>
      </div>
      <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-stone-100 border border-stone-200">
        <div
          className={cn(
            "h-full rounded-full transition-all duration-500",
            pct >= 85 ? "bg-emerald-600" : pct >= 70 ? "bg-amber-500" : "bg-red-600",
          )}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

/* ---------------- Risk ---------------- */

const RISK: Record<RiskLevel, string> = {
  low: "bg-emerald-50 text-emerald-700 border-emerald-200",
  elevated: "bg-amber-100 text-amber-800 border-amber-300",
  high: "bg-red-100 text-red-700 border-red-200",
  critical: "bg-red-600 text-white border-red-600",
};

export function RiskPill({ risk }: { risk: RiskLevel }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded px-2.5 py-0.5 text-[10px] font-black uppercase tracking-wider border",
        RISK[risk] || RISK.low,
      )}
    >
      {risk} risk
    </span>
  );
}

/* ---------------- Sync / offline ---------------- */

const SYNC: Record<SyncState, { label: string; Icon: typeof Check; cls: string }> = {
  saved_local: { label: "Saved locally", Icon: CloudOff, cls: "text-stone-500" },
  uploading: { label: "Uploading", Icon: CloudUpload, cls: "text-sky-600" },
  uploaded: { label: "Uploaded", Icon: Check, cls: "text-emerald-600" },
  failed: { label: "Failed — retry", Icon: RefreshCw, cls: "text-red-600" },
};

export function SyncIndicator({ state }: { state: SyncState }) {
  const s = SYNC[state] || SYNC.uploaded;
  return (
    <span className={cn("inline-flex items-center gap-1.5 text-xs font-medium", s.cls)}>
      <s.Icon className={cn("size-3.5", state === "uploading" && "animate-pulse")} />
      {s.label}
    </span>
  );
}

export function OfflineBanner({ message }: { message: string }) {
  return (
    <div className="flex items-start gap-3 rounded-lg border border-sky-200 bg-sky-50 px-4 py-3">
      <CloudOff className="mt-0.5 size-5 shrink-0 text-sky-600" />
      <p className="text-sm leading-snug text-sky-900">{message}</p>
    </div>
  );
}

/* ---------------- Generic states ---------------- */

export function EmptyState({
  icon: Icon = Info,
  title,
  body,
  action,
}: {
  icon?: typeof Info;
  title: string;
  body: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-stone-200 bg-white px-6 py-12 text-center">
      <div className="mb-3 flex size-11 items-center justify-center rounded-full bg-stone-100 text-stone-500">
        <Icon className="size-5" />
      </div>
      <h3 className="text-base font-bold text-stone-800">{title}</h3>
      <p className="mt-1 max-w-sm text-sm text-stone-500">{body}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function LoadingState({ label = "Loading" }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2 rounded-xl border border-stone-200 bg-white px-6 py-10 text-sm text-stone-500">
      <Loader2 className="size-4 animate-spin text-emerald-700" />
      {label}…
    </div>
  );
}

export function ErrorState({
  title = "Something went wrong",
  body,
  onRetry,
}: {
  title?: string;
  body: string;
  onRetry?: () => void;
}) {
  return (
    <div className="rounded-xl border border-red-200 bg-red-50 px-5 py-4">
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 size-5 shrink-0 text-red-600" />
        <div>
          <h3 className="text-sm font-bold text-red-800">{title}</h3>
          <p className="mt-1 text-sm text-red-700">{body}</p>
          {onRetry && (
            <button
              onClick={onRetry}
              className="mt-3 inline-flex items-center gap-1.5 rounded-md border border-red-300 bg-white px-3 py-1.5 text-xs font-bold text-red-700 hover:bg-red-50 transition"
            >
              <RefreshCw className="size-3.5" /> Try again
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

/* ---------------- Stat tile ---------------- */

export function StatTile({
  label,
  value,
  hint,
  tone = "neutral",
  Icon,
}: {
  label: string;
  value: string | number;
  hint?: string;
  tone?: "neutral" | "critical" | "pending" | "verified" | "info";
  Icon?: typeof Info;
}) {
  const tones = {
    neutral: "text-stone-900",
    critical: "text-red-600",
    pending: "text-amber-600",
    verified: "text-emerald-700",
    info: "text-sky-700",
  } as const;

  const iconColors = {
    neutral: "text-stone-400",
    critical: "text-red-500",
    pending: "text-amber-500",
    verified: "text-emerald-500",
    info: "text-sky-500",
  } as const;

  return (
    <div className="field-card p-5 bg-white">
      <div className="flex items-center justify-between">
        <span className="text-[10px] font-bold uppercase tracking-wider text-stone-400">
          {label}
        </span>
        {Icon && <Icon className={cn("size-4", iconColors[tone])} />}
      </div>
      <div className={cn("num mt-2 text-3xl font-extrabold leading-none", tones[tone])}>
        {value}
      </div>
      {hint && <p className="mt-2 text-xs text-stone-500 font-medium">{hint}</p>}
    </div>
  );
}
