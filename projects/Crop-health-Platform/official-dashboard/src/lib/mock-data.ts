// Official surveillance data model and baseline state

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
  diseaseCode: string;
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
  advisory?: string;
  expertNote?: string;
  expert?: string;
  eventId?: string;
  followUpOf?: string;
  boxes: { x: number; y: number; w: number; h: number; label: string; score: number }[];
}

export interface PriorityEvent {
  id: string;
  type: "cluster" | "hotspot" | "outbreak";
  disease: string;
  crop: string;
  area: string;
  district: string;
  cases: number;
  windowHours: number;
  radiusKm: number;
  risk: RiskLevel;
  spatialRisk: number;
  weatherRisk: number;
  diagnosticConfidence: number;
  severity: Severity;
  lat: number;
  lng: number;
  pendingValidation: number;
  detectedAt: string;
}

export const FIELDS: Field[] = [
  {
    id: "FLD-101",
    name: "Kizhakke Paddy Plot",
    crop: "Rice",
    areaHa: 1.2,
    village: "Palakkad",
    district: "Palakkad",
    lat: 10.776,
    lng: 76.654,
    lastObservation: "2026-09-01T06:40:00Z",
    openAdvisories: 1,
    status: "affected",
  },
  {
    id: "FLD-102",
    name: "Riverside Banana Row",
    crop: "Banana",
    areaHa: 0.6,
    village: "Thrissur",
    district: "Thrissur",
    lat: 10.527,
    lng: 76.214,
    lastObservation: "2026-08-30T11:10:00Z",
    openAdvisories: 0,
    status: "watch",
  },
  {
    id: "FLD-103",
    name: "Hill Pepper Garden",
    crop: "Black Pepper",
    areaHa: 0.4,
    village: "Idukki",
    district: "Idukki",
    lat: 9.85,
    lng: 76.97,
    lastObservation: "2026-08-24T05:20:00Z",
    openAdvisories: 0,
    status: "healthy",
  },
];

export const OBSERVATIONS: Observation[] = [
  {
    id: "OBS-2411",
    fieldId: "FLD-101",
    fieldName: "Kizhakke Paddy Plot",
    crop: "Rice",
    disease: "Bacterial Leaf Blight",
    diseaseCode: "BLB",
    severity: "high",
    confidence: 0.91,
    submittedAt: "2026-09-01T06:40:00Z",
    status: "verified",
    sync: "uploaded",
    village: "Palakkad",
    district: "Palakkad",
    lat: 10.776,
    lng: 76.654,
    hasAdvisory: true,
    hasVoiceNote: true,
    advisory:
      "Drain the plot for 2 days and avoid top-dressing nitrogen this week. Spray copper oxychloride 0.25% in the early morning, covering leaf undersides. Remove and burn severely blighted tillers. Re-photograph the same patch after 5 days.",
    expertNote:
      "Lesion margins and yellow halo are consistent with Xanthomonas oryzae. Field is water-logged, which matches the spread pattern in the ward.",
    expert: "Dr. A. Menon, District Agronomist",
    eventId: "EVT-07",
    boxes: [
      { x: 12, y: 18, w: 34, h: 26, label: "BLB lesion", score: 0.93 },
      { x: 54, y: 48, w: 28, h: 22, label: "BLB lesion", score: 0.87 },
    ],
  },
  {
    id: "OBS-2419",
    fieldId: "FLD-102",
    fieldName: "Riverside Banana Row",
    crop: "Banana",
    disease: "Sigatoka Leaf Spot",
    diseaseCode: "SIG",
    severity: "moderate",
    confidence: 0.78,
    submittedAt: "2026-09-02T04:05:00Z",
    status: "pending",
    sync: "uploaded",
    village: "Thrissur",
    district: "Thrissur",
    lat: 10.527,
    lng: 76.214,
    hasAdvisory: false,
    hasVoiceNote: false,
    eventId: "EVT-09",
    boxes: [{ x: 30, y: 26, w: 40, h: 34, label: "Leaf spot", score: 0.78 }],
  },
  {
    id: "OBS-2402",
    fieldId: "FLD-103",
    fieldName: "Hill Pepper Garden",
    crop: "Black Pepper",
    disease: "No disease detected",
    diseaseCode: "NONE",
    severity: "low",
    confidence: 0.96,
    submittedAt: "2026-08-24T05:20:00Z",
    status: "verified",
    sync: "uploaded",
    village: "Idukki",
    district: "Idukki",
    lat: 9.85,
    lng: 76.97,
    hasAdvisory: false,
    hasVoiceNote: false,
    expertNote: "Foliage healthy. Continue routine monitoring every 10 days.",
    expert: "Dr. S. Pillai",
    boxes: [],
  },
  {
    id: "OBS-2388",
    fieldId: "FLD-101",
    fieldName: "Kizhakke Paddy Plot",
    crop: "Rice",
    disease: "Brown Spot",
    diseaseCode: "BS",
    severity: "low",
    confidence: 0.64,
    submittedAt: "2026-08-19T07:15:00Z",
    status: "rejected",
    sync: "uploaded",
    village: "Palakkad",
    district: "Palakkad",
    lat: 10.78,
    lng: 76.66,
    hasAdvisory: false,
    hasVoiceNote: true,
    expertNote:
      "Marks are physical damage from wind abrasion, not fungal. No treatment needed; resubmit if spots enlarge.",
    expert: "Dr. A. Menon",
    boxes: [{ x: 42, y: 40, w: 20, h: 18, label: "Spot", score: 0.64 }],
  },
  {
    id: "OBS-2431",
    fieldId: "FLD-101",
    fieldName: "Kizhakke Paddy Plot",
    crop: "Rice",
    disease: "Bacterial Leaf Blight",
    diseaseCode: "BLB",
    severity: "moderate",
    confidence: 0.83,
    submittedAt: "2026-09-02T05:02:00Z",
    status: "pending",
    sync: "saved_local",
    village: "Palakkad",
    district: "Palakkad",
    lat: 10.775,
    lng: 76.652,
    hasAdvisory: false,
    hasVoiceNote: true,
    followUpOf: "OBS-2411",
    eventId: "EVT-07",
    boxes: [{ x: 22, y: 30, w: 30, h: 24, label: "BLB lesion", score: 0.83 }],
  },
];

export const QUEUE: Observation[] = [
  OBSERVATIONS[1]!,
  OBSERVATIONS[4]!,
  {
    id: "OBS-2427",
    fieldId: "FLD-204",
    fieldName: "Chelakkara Paddy 4",
    crop: "Rice",
    disease: "Rice Blast",
    diseaseCode: "BLAST",
    severity: "severe",
    confidence: 0.88,
    submittedAt: "2026-09-02T03:41:00Z",
    status: "pending",
    sync: "uploaded",
    village: "Chelakkara",
    district: "Thrissur",
    lat: 10.69,
    lng: 76.34,
    hasAdvisory: false,
    hasVoiceNote: false,
    eventId: "EVT-07",
    boxes: [
      { x: 18, y: 22, w: 26, h: 20, label: "Blast lesion", score: 0.88 },
      { x: 52, y: 55, w: 22, h: 18, label: "Blast lesion", score: 0.71 },
    ],
  },
  {
    id: "OBS-2422",
    fieldId: "FLD-311",
    fieldName: "Kuttanad Block C",
    crop: "Rice",
    disease: "Sheath Blight",
    diseaseCode: "SHB",
    severity: "high",
    confidence: 0.69,
    submittedAt: "2026-09-01T23:12:00Z",
    status: "pending",
    sync: "uploaded",
    village: "Kuttanad",
    district: "Alappuzha",
    lat: 9.39,
    lng: 76.4,
    hasAdvisory: false,
    hasVoiceNote: true,
    boxes: [{ x: 36, y: 34, w: 30, h: 30, label: "Sheath lesion", score: 0.69 }],
  },
];

export const EVENTS: PriorityEvent[] = [
  {
    id: "EVT-07",
    type: "outbreak",
    disease: "Bacterial Leaf Blight",
    crop: "Rice",
    area: "Palakkad – Chelakkara belt",
    district: "Palakkad",
    cases: 34,
    windowHours: 72,
    radiusKm: 8.4,
    risk: "critical",
    spatialRisk: 0.86,
    weatherRisk: 0.79,
    diagnosticConfidence: 0.88,
    severity: "severe",
    lat: 10.74,
    lng: 76.52,
    pendingValidation: 6,
    detectedAt: "2026-09-01T18:00:00Z",
  },
  {
    id: "EVT-09",
    type: "cluster",
    disease: "Sigatoka Leaf Spot",
    crop: "Banana",
    area: "Thrissur river plain",
    district: "Thrissur",
    cases: 12,
    windowHours: 96,
    radiusKm: 4.1,
    risk: "high",
    spatialRisk: 0.61,
    weatherRisk: 0.72,
    diagnosticConfidence: 0.74,
    severity: "high",
    lat: 10.52,
    lng: 76.22,
    pendingValidation: 3,
    detectedAt: "2026-09-01T09:30:00Z",
  },
  {
    id: "EVT-11",
    type: "hotspot",
    disease: "Quick Wilt",
    crop: "Black Pepper",
    area: "Idukki high range",
    district: "Idukki",
    cases: 7,
    windowHours: 120,
    radiusKm: 5.6,
    risk: "elevated",
    spatialRisk: 0.44,
    weatherRisk: 0.58,
    diagnosticConfidence: 0.66,
    severity: "moderate",
    lat: 9.86,
    lng: 76.95,
    pendingValidation: 2,
    detectedAt: "2026-08-31T14:10:00Z",
  },
  {
    id: "EVT-12",
    type: "cluster",
    disease: "Sheath Blight",
    crop: "Rice",
    area: "Kuttanad lower block",
    district: "Alappuzha",
    cases: 9,
    windowHours: 48,
    radiusKm: 3.2,
    risk: "high",
    spatialRisk: 0.57,
    weatherRisk: 0.65,
    diagnosticConfidence: 0.7,
    severity: "high",
    lat: 9.4,
    lng: 76.41,
    pendingValidation: 4,
    detectedAt: "2026-09-02T01:15:00Z",
  },
];

export const DISEASE_DISTRIBUTION = [
  { name: "Bacterial Leaf Blight", value: 214 },
  { name: "Rice Blast", value: 158 },
  { name: "Sigatoka", value: 96 },
  { name: "Sheath Blight", value: 71 },
  { name: "Quick Wilt", value: 38 },
];

export const SEVERITY_DISTRIBUTION = [
  { name: "Low", value: 182, key: "low" },
  { name: "Moderate", value: 241, key: "moderate" },
  { name: "High", value: 128, key: "high" },
  { name: "Severe", value: 44, key: "severe" },
];

export const TREND_14D = [
  { day: "20 Aug", observations: 38, confirmed: 12 },
  { day: "22 Aug", observations: 44, confirmed: 17 },
  { day: "24 Aug", observations: 41, confirmed: 15 },
  { day: "26 Aug", observations: 57, confirmed: 26 },
  { day: "28 Aug", observations: 63, confirmed: 31 },
  { day: "30 Aug", observations: 78, confirmed: 44 },
  { day: "01 Sep", observations: 96, confirmed: 58 },
];

export const PIPELINE = [
  { stage: "Ingestion", state: "operational", detail: "112 img/hr" },
  { stage: "AI inference", state: "operational", detail: "avg 1.8 s" },
  { stage: "Geospatial analysis", state: "operational", detail: "PostGIS sync 40 s ago" },
  { stage: "Cluster detection", state: "degraded", detail: "queue backlog 14" },
  { stage: "Advisory dispatch", state: "operational", detail: "0 failures" },
];

export function relTime(iso: string) {
  const diff = Date.now() - new Date(iso).getTime();
  const h = Math.round(diff / 3_600_000);
  if (h < 1) return "just now";
  if (h < 24) return `${h} h ago`;
  return `${Math.round(h / 24)} d ago`;
}

export function fmtTime(iso: string) {
  return new Date(iso).toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}
