// farmer-app/src/screens/AlertScreen.jsx
import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';

// Architecture-defined components
import AlertCard from '../components/AlertCard';
import TtsPlayer from '../components/TtsPlayer';

// Architecture-defined service (REST endpoint abstraction)
import alertService from '../services/alertService';

/**
 * AlertScreen — displays emergency disease warnings, regional outbreak
 * banners, and audio playback controls for advisories.
 *
 * Composition rule (locked):
 *   AlertScreen owns TtsPlayer composition.
 *   AlertCard does NOT render TtsPlayer internally.
 *
 * Data flow:
 *   AlertScreen
 *     → alertService.getAlerts()
 *     → api.js
 *     → FastAPI
 *     → Alert[]
 *     → AlertCard (+ TtsPlayer when advisory exists)
 *
 * Does NOT:
 *   - calculate risk
 *   - detect outbreaks
 *   - perform AI inference
 *   - query PostGIS
 *   - call weather APIs
 *   - generate advisories
 *   - send notifications
 *   - call fetch() directly
 */
const AlertScreen = () => {
  const { t } = useTranslation();

  // ── Screen state (locked: alerts[], loading, error) ──────
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // ── Data fetch ───────────────────────────────────────────
  const loadAlerts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await alertService.getAlerts();
      const allAlerts = Array.isArray(data) ? data : [];

      // Defensive client-side filter: exclude alerts that have already expired.
      // The backend is authoritative for ordering and active status, but we
      // filter defensively in case stale records are returned.
      const now = Date.now();
      const activeAlerts = allAlerts.filter((alert) => {
        if (!alert.expires_at) return true;
        const expiry = new Date(alert.expires_at).getTime();
        return Number.isFinite(expiry) && expiry >= now;
      });

      setAlerts(activeAlerts);
    } catch (err) {
      setError(t('errors.network'));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    loadAlerts();
  }, [loadAlerts]);

  // ── UI State: LOADING ────────────────────────────────────
  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 p-4">
        <h1 className="text-xl font-bold text-gray-900 mb-4">
          {t('alerts.title')}
        </h1>
        <div
          className="flex items-center justify-center py-12"
          role="status"
          aria-live="polite"
        >
          <p className="text-gray-600">{t('common.loading')}</p>
        </div>
      </div>
    );
  }

  // ── UI State: ERROR ──────────────────────────────────────
  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 p-4">
        <h1 className="text-xl font-bold text-gray-900 mb-4">
          {t('alerts.title')}
        </h1>
        <div
          className="bg-red-50 border border-red-200 text-red-700 p-4 rounded-md text-center"
          role="alert"
        >
          <p className="mb-3">{error}</p>
          <button
            type="button"
            onClick={loadAlerts}
            className="bg-red-600 text-white px-4 py-2 rounded-md font-medium hover:bg-red-700 transition"
          >
            {t('common.retry')}
          </button>
        </div>
      </div>
    );
  }

  // ── UI State: EMPTY ──────────────────────────────────────
  if (alerts.length === 0) {
    return (
      <div className="min-h-screen bg-gray-50 p-4">
        <h1 className="text-xl font-bold text-gray-900 mb-4">
          {t('alerts.title')}
        </h1>
        <div className="bg-white border border-gray-200 rounded-md p-8 text-center">
          <p className="text-gray-600">{t('alerts.noAlerts')}</p>
        </div>
      </div>
    );
  }

  // ── UI State: SUCCESS (populated) ────────────────────────
  // Render in backend-provided order (authoritative ordering).
  return (
    <div className="min-h-screen bg-gray-50 p-4 pb-24">
      <h1 className="text-xl font-bold text-gray-900 mb-4">
        {t('alerts.title')}
      </h1>

      <ul className="space-y-4">
        {alerts.map((alert) => (
          <li key={alert.id} className="space-y-2">
            {/* Architecture: AlertCard is the standardized presentation component.
                It receives the full alert object and does NOT render TtsPlayer. */}
            <AlertCard alert={alert} />

            {/* Architecture: AlertScreen composes TtsPlayer when an advisory exists.
                TtsPlayer receives only the advisory text for SpeechSynthesis playback.
                The active language comes from the application's i18n state. */}
            {alert.advisory && (
              <div className="bg-white border border-gray-200 rounded-md p-3">
                <p className="text-xs font-medium text-gray-500 mb-2">
                  {t('alerts.listenAdvisory')}
                </p>
                <TtsPlayer text={alert.advisory.text} />
                <p className="text-xs text-gray-500 mt-2">
                  {t('alerts.followInstructions')}
                </p>
              </div>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
};

export default AlertScreen;