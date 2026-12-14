// Shared farmer-facing types and formatting helpers.
// Runtime observation, field, alert, and validation data must come from the FastAPI API.

export type ValidationStatus = "pending" | "verified" | "rejected" | "corrected";
export type Severity = "low" | "moderate" | "high" | "severe";
export type SyncState = "saved_local" | "uploading" | "uploaded" | "failed";
export type RiskLevel = "low" | "elevated" | "high" | "critical";

export interface Field {
  id: string;
  name: string;
  crop: string;
  areaHa: number;
  village: string;
  district: string;
  lat: number;
  lng: number;
  lastObservation: string | null;
  openAdvisories: number;
  status: "healthy" | "watch" | "affected";
}

export interface Observation {
  id: string;
  fieldId: string;
  fieldName: string;
  crop: string;
  disease: string;
  diseaseCode?: string;
  severity: Severity;
  confidence: number;
  submittedAt: string;
  status: ValidationStatus;
  sync: SyncState;
  village: string;
  district: string;
  lat: number;
  lng: number;
  hasAdvisory: boolean;
  hasVoiceNote: boolean;
  imageUrl?: string;
  advisory?: string;
  expertNote?: string;
  expert?: string;
  eventId?: string;
  followUpOf?: string;
  boxes: { x: number; y: number; w: number; h: number; label: string; score: number }[];
}

export function relTime(iso?: string | null) {
  if (!iso) return "—";
  const timestamp = new Date(iso).getTime();
  if (isNaN(timestamp)) return "—";
  const diff = Date.now() - timestamp;
  const h = Math.max(0, Math.round(diff / 3_600_000));
  if (h < 1) return "just now";
  if (h < 24) return `${h} h ago`;
  return `${Math.round(h / 24)} d ago`;
}

export function fmtTime(iso?: string | null) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return "—";
  return d.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

