const rawApiUrl = (import.meta.env?.VITE_API_URL || '/api/v1').replace(/\/$/, "");
const BASE_URL = rawApiUrl.endsWith('/api/v1') ? rawApiUrl : (rawApiUrl ? `${rawApiUrl}/api/v1` : '/api/v1');

class DashboardApi {
  constructor(baseUrl = BASE_URL) {
    this.baseUrl = baseUrl;
  }

  async fetchJson(endpoint, options = {}) {
    const url = endpoint.startsWith('http') ? endpoint : `${this.baseUrl}${endpoint.startsWith('/') ? '' : '/'}${endpoint}`;
    const token = localStorage.getItem('cropguard_official_token');
    const headers = {
      'Content-Type': 'application/json',
      'Bypass-Tunnel-Reminder': 'true',
      ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    };


    try {
      const res = await fetch(url, { ...options, headers });
      if (!res.ok) throw new Error(`HTTP ${res.status}: ${res.statusText}`);
      return await res.json();
    } catch (e) {
      console.warn(`DashboardApi call to ${endpoint} failed, utilizing local state fallback:`, e);
      throw e;
    }
  }

  async getSurveillanceReport() {
    return this.fetchJson('/reports/latest');
  }

  async getObservations() {
    const res = await this.fetchJson('/observations');
    return Array.isArray(res) ? res : (res.items || res.observations || []);
  }

  async getExpertQueue() {
    const res = await this.fetchJson('/expert-review/queue');
    return Array.isArray(res) ? res : (res.queue || []);
  }

  async submitExpertValidation(payload) {
    return this.fetchJson('/expert-review/validate', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  async triggerRiskAlert(payload) {
    return this.fetchJson('/alerts/trigger', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  async getAlerts() {
    const res = await this.fetchJson('/alerts?status_filter=active');
    return Array.isArray(res) ? res : (res.items || res.alerts || []);
  }

  async getFields() {
    const res = await this.fetchJson('/fields');
    return Array.isArray(res) ? res : (res.items || res.fields || []);
  }

  async getDigitalTwinState(fieldId = 'FIELD-001') {
    return this.fetchJson(`/digital-twin/${fieldId}`);
  }
}

export const dashboardApi = new DashboardApi();
export default dashboardApi;
