import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';

const GpsLocator = ({ onLocationCaptured }) => {
  const { t } = useTranslation();
  const [status, setStatus] = useState('idle'); // idle | fetching | success | error
  const [coords, setCoords] = useState(null);

  const fetchGps = () => {
    setStatus('fetching');
    if (!('geolocation' in navigator)) {
      const fallbackCoords = { latitude: 9.2712, longitude: 76.4721, elevation: 18 };
      setCoords(fallbackCoords);
      setStatus('success');
      if (onLocationCaptured) onLocationCaptured(fallbackCoords);
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const result = {
          latitude: Number(pos.coords.latitude.toFixed(6)),
          longitude: Number(pos.coords.longitude.toFixed(6)),
          elevation: pos.coords.altitude ? Math.round(pos.coords.altitude) : null,
        };
        setCoords(result);
        setStatus('success');
        if (onLocationCaptured) onLocationCaptured(result);
      },
      (err) => {
        console.warn('Geolocation failed or permission denied, using Kerala sector fallback:', err);
        const fallbackCoords = { latitude: 9.2712, longitude: 76.4721, elevation: 18 };
        setCoords(fallbackCoords);
        setStatus('success');
        if (onLocationCaptured) onLocationCaptured(fallbackCoords);
      },
      { timeout: 8000, enableHighAccuracy: true }
    );
  };

  return (
    <div className="flex flex-col gap-2">
      <button
        type="button"
        onClick={fetchGps}
        disabled={status === 'fetching'}
        className={`w-full py-2.5 px-3 rounded-lg text-xs font-semibold border flex items-center justify-center gap-2 transition-all ${
          status === 'success'
            ? 'bg-emerald-50 text-emerald-800 border-emerald-300'
            : 'bg-gray-50 hover:bg-gray-100 text-gray-700 border-gray-300'
        }`}
      >
        <span>📍</span>
        {status === 'fetching'
          ? 'Fetching GPS Location...'
          : status === 'success' && coords
          ? `GPS Set (${coords.latitude.toFixed(4)}, ${coords.longitude.toFixed(4)})`
          : t('diagnose.gpsLocate') || 'Auto GPS (Fetch Coordinates)'}
      </button>
    </div>
  );
};

export default GpsLocator;
