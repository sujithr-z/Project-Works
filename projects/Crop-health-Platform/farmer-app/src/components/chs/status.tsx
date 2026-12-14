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
import type { ReactNode } from "react";
import { cn, formatDiseaseName } from "@/lib/utils";
import type { RiskLevel, Severity, SyncState, ValidationStatus } from "@/lib/mock-data";

/* ---------------- Validation status badge ---------------- */

const STATUS_MAP: Record<
  ValidationStatus | "alert" | "priority",
  { label: string; cls: string; Icon: typeof Check }
> = {
  pending: {
    label: "Pending expert validation",
    cls: "bg-pending-soft text-pending border-pending/30",
    Icon: CircleDashed,
  },
  verified: {
    label: "Expert verified",
    cls: "bg-verified-soft text-verified border-verified/30",
    Icon: BadgeCheck,
  },
  corrected: {
    label: "Corrected by expert",
    cls: "bg-info-soft text-info border-info/30",
    Icon: RefreshCw,
  },
  rejected: {
    label: "Rejected by expert",
    cls: "bg-inactive-soft text-inactive border-inactive/30",
    Icon: Ban,
  },
  alert: {
    label: "Alert",
    cls: "bg-pending-soft text-pending border-pending/30",
    Icon: AlertTriangle,
  },
  priority: {
    label: "High priority",
    cls: "bg-critical-soft text-critical border-critical/30",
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
  const s = STATUS_MAP[status];
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border font-medium",
        s.cls,
        size === "sm" ? "px-2 py-0.5 text-[11px]" : "px-2.5 py-1 text-xs",
      )}
    >
      <s.Icon className={size === "sm" ? "size-3" : "size-3.5"} strokeWidth={2.2} />
      {label ?? s.label}
    </span>
  );
}

/* ---------------- Severity ---------------- */

const SEV: Record<Severity, { label: string; color: string; bars: number }> = {
  low: { label: "Low", color: "bg-sev-low", bars: 1 },
  moderate: { label: "Moderate", color: "bg-sev-moderate", bars: 2 },
  high: { label: "High", color: "bg-sev-high", bars: 3 },
  severe: { label: "Severe", color: "bg-sev-severe", bars: 4 },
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
  const s = SEV[severity];
  return (
    <span className={cn("inline-flex items-center gap-2", className)}>
      <span className="flex items-end gap-[3px]" aria-hidden>
        {[1, 2, 3, 4].map((i) => (
          <span
            key={i}
            className={cn(
              "w-[4px] rounded-[1px]",
              i <= s.bars ? s.color : "bg-border",
              i === 1 && "h-2",
              i === 2 && "h-3",
              i === 3 && "h-4",
              i === 4 && "h-5",
            )}
          />
        ))}
      </span>
      {showLabel && (
        <span className="text-xs font-semibold text-foreground">{s.label} severity</span>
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
          ? "border-verified/25 bg-verified-soft text-verified"
          : "border-border bg-surface-2 text-foreground",
      )}
    >
      {showCode && <span className="num text-[10px] font-medium text-muted-foreground opacity-75">{code}</span>}
      <span className="truncate max-w-[200px]">{formatted}</span>
    </span>
  );
}


/* ---------------- Confidence ---------------- */

export function ConfidenceMeter({ value, compact }: { value: number; compact?: boolean }) {
  const pct = Math.round(value * 100);
  return (
    <div className={cn("w-full", compact && "max-w-[140px]")}>
      <div className="flex items-baseline justify-between">
        <span className="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">
          AI confidence
        </span>
        <span className="num text-sm font-semibold">{pct}%</span>
      </div>
      <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-muted">
        <div
          className={cn(
            "h-full rounded-full",
            pct >= 85 ? "bg-verified" : pct >= 70 ? "bg-pending" : "bg-critical",
          )}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

/* ---------------- Risk ---------------- */

const RISK: Record<RiskLevel, string> = {
  low: "bg-verified-soft text-verified border-verified/30",
  elevated: "bg-pending-soft text-pending border-pending/30",
  high: "bg-critical-soft text-critical border-critical/30",
  critical: "bg-critical text-destructive-foreground border-critical",
};

export function RiskPill({ risk }: { risk: RiskLevel }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded border px-2 py-0.5 text-[11px] font-bold uppercase tracking-wider",
        RISK[risk],
      )}
    >
      {risk} risk
    </span>
  );
}

/* ---------------- Sync / offline ---------------- */

const SYNC: Record<SyncState, { label: string; Icon: typeof Check; cls: string }> = {
  saved_local: { label: "Saved locally", Icon: CloudOff, cls: "text-muted-foreground" },
  uploading: { label: "Uploading", Icon: CloudUpload, cls: "text-info" },
  uploaded: { label: "Uploaded", Icon: Check, cls: "text-verified" },
  failed: { label: "Failed — retry", Icon: RefreshCw, cls: "text-critical" },
};

export function SyncIndicator({ state }: { state: SyncState }) {
  const s = SYNC[state];
  return (
    <span className={cn("inline-flex items-center gap-1.5 text-xs font-medium", s.cls)}>
      <s.Icon className={cn("size-3.5", state === "uploading" && "animate-pulse")} />
      {s.label}
    </span>
  );
}

export function OfflineBanner({ message }: { message: string }) {
  return (
    <div className="flex items-start gap-3 rounded-lg border border-info/25 bg-info-soft px-4 py-3">
      <CloudOff className="mt-0.5 size-5 shrink-0 text-info" />
      <p className="text-sm leading-snug text-foreground">{message}</p>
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
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-border bg-surface px-6 py-12 text-center">
      <div className="mb-3 flex size-11 items-center justify-center rounded-full bg-muted">
        <Icon className="size-5 text-muted-foreground" />
      </div>
      <h3 className="text-base font-semibold">{title}</h3>
      <p className="mt-1 max-w-sm text-sm text-muted-foreground">{body}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function LoadingState({ label = "Loading" }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2 rounded-lg border border-border bg-surface px-6 py-10 text-sm text-muted-foreground">
      <Loader2 className="size-4 animate-spin" />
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
    <div className="rounded-lg border border-critical/25 bg-critical-soft px-5 py-4">
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 size-5 shrink-0 text-critical" />
        <div>
          <h3 className="text-sm font-semibold text-critical">{title}</h3>
          <p className="mt-1 text-sm text-foreground">{body}</p>
          {onRetry && (
            <button
              onClick={onRetry}
              className="mt-3 inline-flex items-center gap-1.5 rounded-md border border-critical/30 bg-surface px-3 py-1.5 text-xs font-semibold text-critical"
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
    neutral: "text-foreground",
    critical: "text-critical",
    pending: "text-pending",
    verified: "text-verified",
    info: "text-info",
  } as const;
  return (
    <div className="field-card p-4">
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
          {label}
        </span>
        {Icon && <Icon className={cn("size-4", tones[tone])} />}
      </div>
      <div className={cn("num mt-2 text-3xl font-semibold leading-none", tones[tone])}>{value}</div>
      {hint && <p className="mt-1.5 text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
}
