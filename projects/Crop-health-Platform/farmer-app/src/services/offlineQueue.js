const QUEUE_KEY = 'cropguard_offline_queue';

export const offlineQueue = {
  async enqueue(payload) {
    try {
      const items = this.getItems();
      // Store lightweight representation if image is File
      const record = {
        id: 'OFFLINE-' + Date.now(),
        timestamp: new Date().toISOString(),
        field_id: payload.field_id,
        crop_id: payload.crop_id,
        symptoms: payload.symptoms,
        latitude: payload.latitude,
        longitude: payload.longitude,
        elevation: payload.elevation,
        hasImage: !!payload.image,
      };
      items.push(record);
      localStorage.setItem(QUEUE_KEY, JSON.stringify(items));
      return record;
    } catch (e) {
      console.error('Failed to enqueue offline item:', e);
      throw e;
    }
  },

  getItems() {
    try {
      const raw = localStorage.getItem(QUEUE_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  },

  clear() {
    localStorage.removeItem(QUEUE_KEY);
  }
};

export default offlineQueue;
