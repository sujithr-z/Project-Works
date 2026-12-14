// farmer-app/src/screens/FieldSetupScreen.jsx
import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';

// Architecture-defined component for GPS acquisition
import GpsLocator from '../components/GpsLocator';

// Architecture-defined service (REST endpoint abstraction)
import fieldService from '../services/fieldService';

/**
 * Initial form state matching the locked FieldCreate contract.
 */
const INITIAL_FORM = {
  name: '',
  location: {
    latitude: null,
    longitude: null,
    elevation: null,
  },
  boundary: null,
  crop_id: null,
  variety: '',
  planting_date: null,
};

/**
 * FieldSetupScreen — manages farm plot configurations, field boundary
 * definitions, crop varieties, and planting timelines.
 *
 * Data flow:
 *   FieldSetupScreen
 *     → fieldService.getFields/createField/updateField/deleteField
 *     → api.js
 *     → FastAPI
 *     → PostgreSQL/PostGIS
 *
 * Does NOT:
 *   - perform diagnosis
 *   - capture diagnostic images
 *   - run AI
 *   - calculate risk
 *   - perform GIS analysis
 *   - call PostGIS directly
 *   - generate advisories
 *   - perform expert validation
 */
const FieldSetupScreen = () => {
  const { t } = useTranslation();

  // ── Screen state (locked) ────────────────────────────────
  const [fields, setFields] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const [editingField, setEditingField] = useState(null);
  const [form, setForm] = useState(INITIAL_FORM);

  // ── UI state ─────────────────────────────────────────────
  const [showForm, setShowForm] = useState(false);
  const [deleteConfirm, setDeleteConfirm] = useState(null);

  // ── Load fields on mount ─────────────────────────────────
  const loadFields = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fieldService.getFields();
      setFields(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(t('errors.network'));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    loadFields();
  }, [loadFields]);

  // ── GPS location handler (delegates to GpsLocator) ───────
  const handleLocationCaptured = useCallback((coords) => {
    setForm((prev) => ({
      ...prev,
      location: {
        latitude: coords.latitude,
        longitude: coords.longitude,
        elevation: coords.elevation ?? null,
      },
    }));
  }, []);

  // ── Form field handlers ──────────────────────────────────
  const handleFormChange = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  // ── Reset form ───────────────────────────────────────────
  const resetForm = () => {
    setForm(INITIAL_FORM);
    setEditingField(null);
    setShowForm(false);
  };

  // ── Start editing ────────────────────────────────────────
  const handleEdit = (field) => {
    setEditingField(field);
    setForm({
      name: field.name,
      location: field.location || { latitude: null, longitude: null, elevation: null },
      boundary: field.boundary || null,
      crop_id: field.crop?.id || null,
      variety: field.crop?.variety || '',
      planting_date: field.planting_date || null,
    });
    setShowForm(true);
  };

  // ── Save (create or update) ──────────────────────────────
  const handleSave = async (e) => {
    e.preventDefault();
    setError(null);
    setSaving(true);

    // Assemble payload matching locked FieldCreate contract
    const payload = {
      name: form.name,
      location: form.location,
      boundary: form.boundary,
      crop: form.crop_id ? { id: form.crop_id, variety: form.variety || null } : null,
      planting_date: form.planting_date,
    };

    try {
      if (editingField) {
        await fieldService.updateField(editingField.id, payload);
      } else {
        await fieldService.createField(payload);
      }
      resetForm();
      await loadFields();
    } catch (err) {
      setError(t('errors.network'));
    } finally {
      setSaving(false);
    }
  };

  // ── Delete ───────────────────────────────────────────────
  const handleDelete = async () => {
    if (!deleteConfirm) return;
    setError(null);
    setSaving(true);
    try {
      await fieldService.deleteField(deleteConfirm.id);
      setDeleteConfirm(null);
      await loadFields();
    } catch (err) {
      setError(t('errors.network'));
    } finally {
      setSaving(false);
    }
  };

  // ── UI State: LOADING ────────────────────────────────────
  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 p-4">
        <h1 className="text-xl font-bold text-gray-900 mb-4">
          {t('fieldSetup.title')}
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

  // ── Render ───────────────────────────────────────────────
  return (
    <div className="min-h-screen bg-gray-50 p-4 pb-24">
      {/* Header with Add Field button */}
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-xl font-bold text-gray-900">
          {t('fieldSetup.title')}
        </h1>
        {!showForm && (
          <button
            type="button"
            onClick={() => setShowForm(true)}
            className="bg-green-600 text-white px-4 py-2 rounded-md font-medium hover:bg-green-700 transition"
          >
            {t('fieldSetup.addField')}
          </button>
        )}
      </div>

      {/* Error banner */}
      {error && (
        <div
          className="bg-red-50 border border-red-200 text-red-700 p-3 rounded-md text-sm mb-4"
          role="alert"
        >
          {error}
        </div>
      )}

      {/* Form view (create or edit) */}
      {showForm ? (
        <form onSubmit={handleSave} className="bg-white rounded-md shadow p-4 space-y-4">
          <h2 className="text-lg font-semibold text-gray-900">
            {editingField ? t('fieldSetup.editField') : t('fieldSetup.addField')}
          </h2>

          {/* Field name */}
          <div>
            <label htmlFor="field-name" className="block text-sm font-medium text-gray-700 mb-1">
              {t('fieldSetup.fieldName')}
            </label>
            <input
              id="field-name"
              type="text"
              value={form.name}
              onChange={(e) => handleFormChange('name', e.target.value)}
              placeholder={t('fieldSetup.enterFieldName')}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-green-500 focus:border-green-500 outline-none"
              required
              disabled={saving}
            />
          </div>

          {/* GPS Location (delegates to GpsLocator component) */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              {t('gps.location')}
            </label>
            <GpsLocator onLocationCaptured={handleLocationCaptured} />
            {form.location.latitude != null && (
              <p className="mt-1 text-xs text-gray-500">
                {t('gps.latitude')}: {form.location.latitude.toFixed(6)},{' '}
                {t('gps.longitude')}: {form.location.longitude.toFixed(6)}
                {form.location.elevation != null &&
                  `, ${t('gps.elevation')}: ${form.location.elevation}m`}
              </p>
            )}
          </div>

          {/* Boundary (placeholder for V1.1 — no dedicated boundary component in architecture) */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              {t('fieldSetup.defineBoundary')}
            </label>
            <p className="text-xs text-gray-500 italic">
              Field boundary capture will be available in a future update.
            </p>
          </div>

          {/* Crop selection */}
          <div>
            <label htmlFor="crop-select" className="block text-sm font-medium text-gray-700 mb-1">
              {t('fieldSetup.crop')}
            </label>
            <select
              id="crop-select"
              value={form.crop_id || ''}
              onChange={(e) => handleFormChange('crop_id', e.target.value || null)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-green-500 focus:border-green-500 outline-none bg-white"
              disabled={saving}
            >
              <option value="">{t('fieldSetup.selectCrop')}</option>
              {/* TODO: Populate from crop list source (e.g., cropService or backend endpoint) */}
            </select>
          </div>

          {/* Variety */}
          <div>
            <label htmlFor="variety" className="block text-sm font-medium text-gray-700 mb-1">
              {t('fieldSetup.variety')}
            </label>
            <input
              id="variety"
              type="text"
              value={form.variety}
              onChange={(e) => handleFormChange('variety', e.target.value)}
              placeholder={t('fieldSetup.selectVariety')}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-green-500 focus:border-green-500 outline-none"
              disabled={saving}
            />
          </div>

          {/* Planting date */}
          <div>
            <label htmlFor="planting-date" className="block text-sm font-medium text-gray-700 mb-1">
              {t('fieldSetup.plantingDate')}
            </label>
            <input
              id="planting-date"
              type="date"
              value={form.planting_date || ''}
              onChange={(e) => handleFormChange('planting_date', e.target.value || null)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-green-500 focus:border-green-500 outline-none"
              disabled={saving}
            />
          </div>

          {/* Form actions */}
          <div className="flex gap-2 pt-2">
            <button
              type="submit"
              disabled={saving}
              className="flex-1 bg-green-600 text-white py-2 px-4 rounded-md font-medium hover:bg-green-700 disabled:opacity-50 transition"
            >
              {saving ? t('common.loading') : t('fieldSetup.saveField')}
            </button>
            <button
              type="button"
              onClick={resetForm}
              disabled={saving}
              className="flex-1 bg-gray-200 text-gray-800 py-2 px-4 rounded-md font-medium hover:bg-gray-300 disabled:opacity-50 transition"
            >
              {t('common.cancel')}
            </button>
          </div>
        </form>
      ) : fields.length === 0 ? (
        /* ── Empty state ──────────────────────────────────── */
        <div className="bg-white border border-gray-200 rounded-md p-8 text-center">
          <p className="text-gray-600 mb-4">{t('fieldSetup.noFields')}</p>
          <button
            type="button"
            onClick={() => setShowForm(true)}
            className="bg-green-600 text-white px-4 py-2 rounded-md font-medium hover:bg-green-700 transition"
          >
            {t('fieldSetup.addField')}
          </button>
        </div>
      ) : (
        /* ── Field list ───────────────────────────────────── */
        <ul className="space-y-3">
          {fields.map((field) => (
            <li key={field.id} className="bg-white rounded-md shadow p-4">
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1 min-w-0">
                  <h3 className="font-semibold text-gray-900 truncate">
                    {field.name}
                  </h3>
                  {field.crop && (
                    <p className="text-sm text-gray-600">
                      {field.crop.name}
                      {field.crop.variety && ` — ${field.crop.variety}`}
                    </p>
                  )}
                  {field.planting_date && (
                    <p className="text-xs text-gray-500">
                      {t('fieldSetup.plantingDate')}: {field.planting_date}
                    </p>
                  )}
                  {field.location && (
                    <p className="text-xs text-gray-500">
                      {t('gps.latitude')}: {field.location.latitude.toFixed(4)},{' '}
                      {t('gps.longitude')}: {field.location.longitude.toFixed(4)}
                    </p>
                  )}
                </div>
                <div className="flex gap-3 flex-shrink-0">
                  <button
                    type="button"
                    onClick={() => handleEdit(field)}
                    className="text-sm text-green-600 hover:text-green-800 font-medium"
                  >
                    {t('common.edit')}
                  </button>
                  <button
                    type="button"
                    onClick={() => setDeleteConfirm(field)}
                    className="text-sm text-red-600 hover:text-red-800 font-medium"
                  >
                    {t('common.delete')}
                  </button>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}

      {/* ── Delete confirmation modal ──────────────────────── */}
      {deleteConfirm && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-md p-6 max-w-sm w-full space-y-4">
            <h3 className="text-lg font-semibold text-gray-900">
              {t('common.confirm')}
            </h3>
            <p className="text-gray-700">
              Delete "{deleteConfirm.name}"?
            </p>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setDeleteConfirm(null)}
                disabled={saving}
                className="flex-1 bg-gray-200 text-gray-800 py-2 px-4 rounded-md font-medium hover:bg-gray-300 disabled:opacity-50 transition"
              >
                {t('common.cancel')}
              </button>
              <button
                type="button"
                onClick={handleDelete}
                disabled={saving}
                className="flex-1 bg-red-600 text-white py-2 px-4 rounded-md font-medium hover:bg-red-700 disabled:opacity-50 transition"
              >
                {saving ? t('common.loading') : t('common.delete')}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default FieldSetupScreen;