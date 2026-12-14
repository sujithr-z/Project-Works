import api from './api';

export const observationService = {
  /**
   * Submit an observation payload to the FastAPI backend.
   * Handles multipart image upload with metadata.
   */
  async submitObservation(payload) {
    const formData = new FormData();
    if (payload.image) {
      formData.append('image', payload.image);
    }
    if (payload.field_id) formData.append('field_id', payload.field_id);
    // Backend expects 'crop', not 'crop_id'
    if (payload.crop_id) formData.append('crop', payload.crop_id);
    if (payload.symptoms) formData.append('symptoms', payload.symptoms);
    // Backend expects GeoJSON Point as JSON string
    if (payload.latitude !== undefined && payload.latitude !== null &&
        payload.longitude !== undefined && payload.longitude !== null) {
      const locationGeoJSON = JSON.stringify({
        type: 'Point',
        coordinates: [payload.longitude, payload.latitude]
      });
      formData.append('location', locationGeoJSON);
    }
    // elevation and is_follow_up are not expected by backend - removed

    try {
      return await api.post('/observations', formData);
    } catch (err) {
        throw err;
    }
  },

  /**
   * Get observation history for current farmer.
   */
  async getObservationHistory() {
    try {
      const res = await api.get('/observations');
      return Array.isArray(res) ? res : (res.items || res.observations || []);
    } catch (err) {
        throw err;
    }
  },

  async getObservationById(id) {
    return api.get(`/observations/${id}`);
  }
};

export default observationService;
