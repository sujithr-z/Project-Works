import api from './api';

export const weatherService = {
  async getCurrentWeather(lat = 9.2712, lon = 76.4721) {
    try {
      return await api.get(`/weather/current?lat=${lat}&lon=${lon}`);
    } catch {
      return {
        temperature: 28.5,
        humidity: 88,
        wind_speed: 7.4,
        spore_index: 'HIGH',
        condition: 'Humid / Warm Fog',
      };
    }
  },

  async getSporeRisk(lat = 9.2712, lon = 76.4721) {
    try {
      return await api.get(`/weather/spore-risk?lat=${lat}&lon=${lon}`);
    } catch {
      return {
        spore_risk_level: 'HIGH',
        risk_score: 79,
        dominant_pathogen: 'Phytophthora infestans',
      };
    }
  }
};

export default weatherService;
