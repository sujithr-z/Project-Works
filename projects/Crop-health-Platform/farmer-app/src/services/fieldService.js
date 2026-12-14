// farmer-app/src/services/fieldService.js
import api from './api';

/**
 * fieldService — REST abstraction layer for field CRUD operations.
 *
 * Locked contract (V1.1):
 *   createField(data): Promise<Field>
 *   getFields(): Promise<Field[]>
 *   getField(fieldId): Promise<Field>
 *   updateField(fieldId, data): Promise<Field>
 *   deleteField(fieldId): Promise<void>
 *
 * Delegates to api.js which handles base URL and bearer-token injection.
 * FieldSetupScreen does NOT call fetch() or api.js directly.
 */
const fieldService = {
  /**
   * Retrieves all fields for the authenticated farmer.
   * @returns {Promise<Field[]>}
   */
  getFields: async () => {
    const response = await api.get('/fields');
    return response; // api.js returns JSON directly, not wrapped in response.data
  },

  /**
   * Retrieves a single field by ID.
   * @param {string} fieldId
   * @returns {Promise<Field>}
   */
  getField: async (fieldId) => {
    const response = await api.get(`/fields/${fieldId}`);
    return response; // api.js returns JSON directly, not wrapped in response.data
  },

  /**
   * Creates a new field.
   * @param {FieldCreate} data
   * @returns {Promise<Field>}
   */
  createField: async (data) => {
    const response = await api.post('/fields', data);
    return response; // api.js returns JSON directly, not wrapped in response.data
  },

  /**
   * Updates an existing field.
   * @param {string} fieldId
   * @param {FieldUpdate} data
   * @returns {Promise<Field>}
   */
  updateField: async (fieldId, data) => {
    const response = await api.put(`/fields/${fieldId}`, data);
    return response; // api.js returns JSON directly, not wrapped in response.data
  },

  /**
   * Deletes a field by ID.
   * @param {string} fieldId
   * @returns {Promise<void>}
   */
  deleteField: async (fieldId) => {
    await api.delete(`/fields/${fieldId}`);
  },
};

export default fieldService;