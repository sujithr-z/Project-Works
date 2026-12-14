import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';

// Architecture-defined components
import ObservationCard from '../components/ObservationCard';
import TtsPlayer from '../components/TtsPlayer';

// Architecture-defined service (REST endpoint abstraction)
import observationService from '../services/observationService';

const HistoryScreen = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();

  // ── Screen state (locked: observations[], loading, error) ──
  const [observations, setObservations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // ── Data fetch (delegates to observationService → api.js → FastAPI) ──
  // Authentication is handled via bearer-token injection in api.js;
  // the screen does not pass farmer_id or call api.js directly.
  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await observationService.getObservationHistory();
      setObservations(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(t('errors.network'));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  // ── Chronological ordering: newest first by submitted_at ──
  // submitted_at is an ISO-8601 string, so lexicographic sort is correct.
  const sortedObservations = [...observations].sort((a, b) =>
    b.submitted_at.localeCompare(a.submitted_at)
  );

  // ── UI State: LOADING ──
  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 p-4">
        <h1 className="text-xl font-bold text-gray-900 mb-4">
          {t('history.title')}
        </h1>
        <div
          className="flex items-center justify-center py-12"
          role="status"
          aria-live="polite"
        >
          <p className="text-gray-600">{t('history.loadingHistory')}</p>
        </div>
      </div>
    );
  }

  // ── UI State: ERROR ──
  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 p-4">
        <h1 className="text-xl font-bold text-gray-900 mb-4">
          {t('history.title')}
        </h1>
        <div
          className="bg-red-50 border border-red-200 text-red-700 p-4 rounded-md text-center"
          role="alert"
        >
          <p className="mb-3">{error}</p>
          <button
            type="button"
            onClick={loadHistory}
            className="bg-red-600 text-white px-4 py-2 rounded-md font-medium hover:bg-red-700 transition"
          >
            {t('common.retry')}
          </button>
        </div>
      </div>
    );
  }

  // ── UI State: EMPTY ──
  if (sortedObservations.length === 0) {
    return (
      <div className="min-h-screen bg-gray-50 p-4">
        <h1 className="text-xl font-bold text-gray-900 mb-4">
          {t('history.title')}
        </h1>
        <div className="bg-white border border-gray-200 rounded-md p-8 text-center">
          <p className="text-gray-600 mb-4">{t('history.noObservations')}</p>
          <button
            type="button"
            onClick={() => navigate('/diagnose')}
            className="bg-green-600 text-white px-4 py-2 rounded-md font-medium hover:bg-green-700 transition"
          >
            {t('diagnose.startNew')}
          </button>
        </div>
      </div>
    );
  }

  // ── UI State: SUCCESS (populated) ──
  return (
    <div className="min-h-screen bg-gray-50 p-4 pb-24">
      <h1 className="text-xl font-bold text-gray-900 mb-4">
        {t('history.title')}
      </h1>

      <ul className="space-y-4">
        {sortedObservations.map((observation) => (
          <li key={observation.id} className="space-y-2">
            {/* Architecture: ObservationCard is the standardized presentation component.
                It receives the full observation object and does NOT render TtsPlayer. */}
            <ObservationCard observation={observation} />

            {/* Architecture: HistoryScreen composes TtsPlayer when an advisory exists.
                TtsPlayer receives only the advisory text for SpeechSynthesis playback. */}
            {observation.advisory && (
              <div className="bg-white border border-gray-200 rounded-md p-3">
                <p className="text-xs font-medium text-gray-500 mb-2">
                  {t('history.advisory')}
                </p>
                <TtsPlayer text={observation.advisory.text} />
              </div>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
};

export default HistoryScreen;