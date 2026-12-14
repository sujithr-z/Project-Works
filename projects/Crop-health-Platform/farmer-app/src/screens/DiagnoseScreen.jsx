import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import CameraCapture from '../components/CameraCapture';
import GpsLocator from '../components/GpsLocator';
import VoiceInput from '../components/VoiceInput';

import { useSessionStore } from '../state/sessionStore';
import fieldService from '../services/fieldService';
import observationService from '../services/observationService';
import offlineQueue from '../services/offlineQueue';

/* ------------------------------------------------------------------ */
/*  Submission state machine (single source of truth)                 */
/* ------------------------------------------------------------------ */
const STATUS = Object.freeze({
  IDLE: 'idle',
  VALIDATING: 'validating',
  SUBMITTING: 'submitting',
  QUEUED: 'queued',
  PROCESSING: 'processing',
  COMPLETED: 'completed',
  ERROR: 'error',
});

/* ------------------------------------------------------------------ */
/*  DiagnoseScreen — observation workflow orchestrator                */
/* ------------------------------------------------------------------ */
const DiagnoseScreen = () => {
  const { t } = useTranslation();
  const session = useSessionStore((s) => s.session);

  /* ---- A. Observation input state ---- */
  const [fields, setFields] = useState([]);
  const [selectedField, setSelectedField] = useState('');
  const [selectedCrop, setSelectedCrop] = useState('');
  const [capturedImage, setCapturedImage] = useState(null);
  const [symptoms, setSymptoms] = useState('');
  const [location, setLocation] = useState(null);

  /* ---- B. Submission state machine ---- */
  const [submissionStatus, setSubmissionStatus] = useState(STATUS.IDLE);
  const [error, setError] = useState('');

  /* ---- C. UI helpers ---- */
  const [fieldsLoading, setFieldsLoading] = useState(true);

  /* ---------------------------------------------------------------- */
  /*  Fetch farmer's fields on mount via fieldService                 */
  /* ---------------------------------------------------------------- */
  useEffect(() => {
    let cancelled = false;

    const loadFields = async () => {
      try {
        const data = await fieldService.getFields();
        if (!cancelled) setFields(data ?? []);
      } catch {
        if (!cancelled) setError(t('errors.network'));
      } finally {
        if (!cancelled) setFieldsLoading(false);
      }
    };

    loadFields();
    return () => { cancelled = true; };
  }, [t]);

  /* ---------------------------------------------------------------- */
  /*  Component callbacks — data flows UP from reusable components    */
  /* ---------------------------------------------------------------- */
  const handleImageCapture = useCallback((imageFile) => {
    setCapturedImage(imageFile);
  }, []);

  const handleLocationCaptured = useCallback((coords) => {
    setLocation({
      latitude: coords.latitude,
      longitude: coords.longitude,
      elevation: coords.elevation ?? null,
    });
  }, []);

  const handleSymptomTranscript = useCallback((text) => {
    setSymptoms((prev) => (prev ? `${prev} ${text}` : text));
  }, []);

  /* ---------------------------------------------------------------- */
  /*  Validation                                                      */
  /* ---------------------------------------------------------------- */
  const validate = () => {
    if (!selectedField) return t('errors.requiredField');
    if (!selectedCrop) return t('errors.requiredField');
    if (!capturedImage) return t('errors.requiredField');
    if (!location) return t('errors.requiredField');
    // symptoms are optional per architecture — no validation required
    return null;
  };

  /* ---------------------------------------------------------------- */
  /*  Submission orchestrator                                         */
  /* ---------------------------------------------------------------- */
  const handleSubmit = async () => {
    setError('');
    setSubmissionStatus(STATUS.VALIDATING);

    const validationError = validate();
    if (validationError) {
      setError(validationError);
      setSubmissionStatus(STATUS.IDLE);
      return;
    }

    setSubmissionStatus(STATUS.SUBMITTING);

    /*
     * Assemble observation payload using the locked V1.1 contract:
     *   field_id   : UUID
     *   crop_id    : UUID
     *   symptoms   : str | null
     *   latitude   : float
     *   longitude  : float
     *   elevation  : float | null
     *   image      : File (multipart) or base64 (offline queue handles)
     *
     * farmer_id  → derived server-side from bearer token
     * created_at → generated server-side
     * location   → constructed server-side via ST_SetSRID
     */
    const payload = {
      field_id: selectedField,
      crop_id: selectedCrop,
      symptoms: symptoms.trim() || null,
      latitude: location.latitude,
      longitude: location.longitude,
      elevation: location.elevation,
      image: capturedImage,
    };

    try {
      if (navigator.onLine) {
        /* Online path: observationService → api.js → FastAPI */
        await observationService.submitObservation(payload);
        setSubmissionStatus(STATUS.PROCESSING);

        // NOTE: Live diagnosis status updates (polling / WebSocket / SSE)
        // are not yet locked by the architecture. For V1.1 we transition
        // to COMPLETED after a successful submission acknowledgement.
        setSubmissionStatus(STATUS.COMPLETED);
      } else {
        /* Offline path: offlineQueue → IndexedDB → flush on reconnect */
        await offlineQueue.enqueue(payload);
        setSubmissionStatus(STATUS.QUEUED);
      }
    } catch (err) {
      /*
       * Network failure during an online attempt → fall back to
       * the offline queue so the observation is never lost.
       */
      const isNetworkFailure =
        !navigator.onLine ||
        err?.code === 'ERR_NETWORK' ||
        err?.message === 'Network Error';

      if (isNetworkFailure) {
        try {
          await offlineQueue.enqueue(payload);
          setSubmissionStatus(STATUS.QUEUED);
        } catch {
          setSubmissionStatus(STATUS.ERROR);
          setError(t('errors.storageUnavailable'));
        }
      } else {
        setSubmissionStatus(STATUS.ERROR);
        setError(t('errors.server'));
      }
    }
  };

  /* ---------------------------------------------------------------- */
  /*  Reset for a new diagnosis                                       */
  /* ---------------------------------------------------------------- */
  const handleReset = () => {
    setSelectedField('');
    setSelectedCrop('');
    setCapturedImage(null);
    setSymptoms('');
    setLocation(null);
    setSubmissionStatus(STATUS.IDLE);
    setError('');
  };

  /* ---------------------------------------------------------------- */
  /*  Derive available crops from the selected field (if configured)  */
  /* ---------------------------------------------------------------- */
  const activeField = fields.find((f) => f.id === selectedField);
  const availableCrops = activeField?.crops ?? [];

  /* ---------------------------------------------------------------- */
  /*  Render                                                          */
  /* ---------------------------------------------------------------- */
  return (
    <div className="min-h-screen bg-gray-50 p-4 pb-24">
      <h1 className="text-xl font-bold text-green-700 mb-4">
        {t('diagnose.title')}
      </h1>

      {/* ---- Error banner ---- */}
      {error && (
        <div
          className="bg-red-50 border border-red-200 text-red-700 p-3 rounded-md text-sm mb-4"
          role="alert"
        >
          {error}
        </div>
      )}

      {/* ---- Post-submission status (hide the form) ---- */}
      {submissionStatus === STATUS.PROCESSING ||
      submissionStatus === STATUS.COMPLETED ? (
        <div className="bg-white rounded-lg shadow p-6 text-center space-y-4">
          {submissionStatus === STATUS.PROCESSING ? (
            <>
              <div className="animate-spin h-8 w-8 border-4 border-green-500 border-t-transparent rounded-full mx-auto" />
              <p className="text-gray-700">{t('diagnose.processing')}</p>
            </>
          ) : (
            <>
              <div className="text-green-600 text-4xl">✓</div>
              <p className="text-gray-700 font-medium">
                {t('diagnose.diagnosisReady')}
              </p>
            </>
          )}
          <button
            onClick={handleReset}
            className="mt-4 bg-green-600 text-white py-2 px-6 rounded-md font-medium hover:bg-green-700 transition"
          >
            {t('diagnose.startNew')}
          </button>
        </div>
      ) : submissionStatus === STATUS.QUEUED ? (
        <div className="bg-white rounded-lg shadow p-6 text-center space-y-4">
          <div className="text-yellow-500 text-4xl">⏳</div>
          <p className="text-gray-700 font-medium">
            {t('offline.savedOffline')}
          </p>
          <p className="text-gray-500 text-sm">{t('offline.willSync')}</p>
          <button
            onClick={handleReset}
            className="mt-4 bg-green-600 text-white py-2 px-6 rounded-md font-medium hover:bg-green-700 transition"
          >
            {t('diagnose.startNew')}
          </button>
        </div>
      ) : (
        /* ---- Observation assembly form ---- */
        <div className="space-y-6">
          {/* Field selector */}
          <div className="bg-white rounded-lg shadow p-4 space-y-2">
            <label
              htmlFor="field-select"
              className="block text-sm font-medium text-gray-700"
            >
              {t('diagnose.selectField')}
            </label>
            {fieldsLoading ? (
              <p className="text-sm text-gray-500">{t('common.loading')}</p>
            ) : fields.length === 0 ? (
              <p className="text-sm text-gray-500">
                {t('fieldSetup.noFields')}
              </p>
            ) : (
              <select
                id="field-select"
                value={selectedField}
                onChange={(e) => {
                  setSelectedField(e.target.value);
                  setSelectedCrop('');
                }}
                disabled={submissionStatus === STATUS.SUBMITTING}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-green-500 outline-none"
              >
                <option value="">{t('diagnose.selectField')}</option>
                {fields.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.name}
                  </option>
                ))}
              </select>
            )}
          </div>

          {/* Crop selector */}
          <div className="bg-white rounded-lg shadow p-4 space-y-2">
            <label
              htmlFor="crop-select"
              className="block text-sm font-medium text-gray-700"
            >
              {t('diagnose.selectCrop')}
            </label>
            <select
              id="crop-select"
              value={selectedCrop}
              onChange={(e) => setSelectedCrop(e.target.value)}
              disabled={
                !selectedField ||
                availableCrops.length === 0 ||
                submissionStatus === STATUS.SUBMITTING
              }
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-green-500 outline-none disabled:bg-gray-100"
            >
              <option value="">{t('diagnose.selectCrop')}</option>
              {availableCrops.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>

          {/* Camera capture — component owns all media/quality logic */}
          <div className="bg-white rounded-lg shadow p-4 space-y-2">
            <CameraCapture onCapture={handleImageCapture} />
            {capturedImage && (
              <p className="text-sm text-green-600 font-medium">
                ✓ {t('camera.photoClear')}
              </p>
            )}
          </div>

          {/* GPS location — component owns all geolocation logic */}
          <div className="bg-white rounded-lg shadow p-4 space-y-2">
            <GpsLocator onLocationCaptured={handleLocationCaptured} />
            {location && (
              <p className="text-sm text-gray-600">
                {t('gps.latitude')}: {location.latitude.toFixed(6)},{' '}
                {t('gps.longitude')}: {location.longitude.toFixed(6)}
                {location.elevation != null &&
                  `, ${t('gps.elevation')}: ${location.elevation}m`}
              </p>
            )}
          </div>

          {/* Voice symptom input — component owns speech recognition */}
          <div className="bg-white rounded-lg shadow p-4 space-y-2">
            <VoiceInput onTranscript={handleSymptomTranscript} />
          </div>

          {/* Symptom text (editable, populated by voice or manual input) */}
          <div className="bg-white rounded-lg shadow p-4 space-y-2">
            <label
              htmlFor="symptoms"
              className="block text-sm font-medium text-gray-700"
            >
              {t('diagnose.symptoms')}
            </label>
            <textarea
              id="symptoms"
              rows={3}
              value={symptoms}
              onChange={(e) => setSymptoms(e.target.value)}
              placeholder={t('diagnose.describeSymptoms')}
              disabled={submissionStatus === STATUS.SUBMITTING}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-green-500 outline-none resize-none"
            />
          </div>

          {/* Submit button */}
          <button
            onClick={handleSubmit}
            disabled={submissionStatus === STATUS.SUBMITTING}
            className="w-full bg-green-600 text-white py-3 px-4 rounded-lg font-semibold text-lg hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed transition"
          >
            {submissionStatus === STATUS.SUBMITTING
              ? t('diagnose.submitting')
              : t('diagnose.submitObservation')}
          </button>
        </div>
      )}
    </div>
  );
};

export default DiagnoseScreen;