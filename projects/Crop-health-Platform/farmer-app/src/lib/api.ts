const rawApiUrl = (import.meta.env.VITE_API_URL || "/api/v1").replace(/\/$/, "");
const API_BASE = rawApiUrl.endsWith("/api/v1") ? rawApiUrl : `${rawApiUrl}/api/v1`;

export type ApiError = Error & { status?: number; data?: unknown };

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  headers.set("Bypass-Tunnel-Reminder", "true");
  const token = localStorage.getItem("cropguard_token");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error((data as { detail?: string } | null)?.detail || response.statusText) as ApiError;
    error.status = response.status;
    error.data = data;
    throw error;
  }
  return data as T;
}


export type Farmer = { id: string; phone_number: string; name: string; preferred_language: string; is_active: boolean };
export type Field = { id: string; farmer_id: string; name: string; location: { coordinates: [number, number] }; crop_name?: string | null; crop_id?: string | null; variety?: string | null; planting_date?: string | null };
export type Observation = { id: string; field_id: string; crop: string; image_url: string; thumbnail_url?: string | null; location: { coordinates: [number, number] }; diagnosis?: string | null; confidence?: number | null; severity?: "Low" | "Moderate" | "High" | "Severe" | null; expert_status: string; submitted_at: string; created_at: string; updated_at: string; disease_metadata?: Record<string, unknown> | null };
export type Alert = { id: string; observation_id: string; event_type: string; risk_score: number; spatial_score?: number | null; weather_score?: number | null; confidence_score?: number | null; severity_score?: number | null; case_count: number; radius_km: number; window_days: number; location: Record<string, unknown>; status: string; detected_at: string; resolved_at?: string | null; crop?: string | null; diagnosis?: string | null; confidence?: number | null; severity?: string | null; field_id?: string | null; field_name?: string | null };

export const authApi = {
  sendOtp: (phoneNumber: string) => request<{ message: string; development_otp?: string | null }>("/auth/send-otp", { method: "POST", body: JSON.stringify({ phoneNumber }) }),
  verifyOtp: (phoneNumber: string, otp: string) => request<{ access_token: string; token_type: string; expires_in: number; user: Farmer }>("/auth/verify-otp", { method: "POST", body: JSON.stringify({ phoneNumber, otp }) }),
};

export const fieldsApi = {
  list: () => request<Field[]>("/fields"),
};

export const observationsApi = {
  list: (fieldId?: string) => request<Observation[]>(`/observations${fieldId ? `?field_id=${encodeURIComponent(fieldId)}` : ""}`),
  get: (id: string) => request<Observation>(`/observations/${id}`),
  submit: (payload: { image: File; fieldId: string; crop: string; latitude: number; longitude: number; symptoms?: string }) => {
    const body = new FormData();
    body.append("image", payload.image);
    body.append("field_id", payload.fieldId);
    body.append("crop", payload.crop);
    body.append("location", JSON.stringify({ type: "Point", coordinates: [payload.longitude, payload.latitude] }));
    if (payload.symptoms) body.append("symptoms", payload.symptoms);
    return request<Observation>("/observations", { method: "POST", body });
  },
};

export const alertsApi = {
  active: () => request<Alert[]>("/alerts/active"),
};
