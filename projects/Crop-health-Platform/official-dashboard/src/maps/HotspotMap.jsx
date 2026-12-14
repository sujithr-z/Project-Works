import React, { useEffect, useRef, useState } from 'react';

const HotspotMap = ({ observations = [], hotspots = [] }) => {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const layersRef = useRef({ markers: null, clusters: null });

  const [activeLayers, setActiveLayers] = useState({
    markers: true,
    clusters: true,
  });

  const toggleLayer = (layerName) => {
    setActiveLayers((prev) => {
      const updated = { ...prev, [layerName]: !prev[layerName] };
      const layer = layersRef.current[layerName];
      const map = mapInstanceRef.current;
      if (layer && map) {
        if (updated[layerName]) {
          map.addLayer(layer);
        } else {
          map.removeLayer(layer);
        }
      }
      return updated;
    });
  };

  useEffect(() => {
    if (!mapContainerRef.current) return;
    const L = window.L;
    if (!L) return;

    if (!mapInstanceRef.current) {
      const map = L.map(mapContainerRef.current, {
        center: [9.2645, 76.4600], // Kerala Central (Chengannur)
        zoom: 12,
        zoomControl: true,
      });

      L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; OpenStreetMap contributors &copy; CARTO',
        maxZoom: 19,
      }).addTo(map);

      layersRef.current.markers = L.layerGroup().addTo(map);
      layersRef.current.clusters = L.layerGroup().addTo(map);

      mapInstanceRef.current = map;
    }

    const { markers, clusters } = layersRef.current;
    markers.clearLayers();
    clusters.clearLayers();

    // 1. Render PostGIS Hotspot Clusters with true metric radius
    hotspots.forEach((spot) => {
      const lat = spot.lat ?? spot.centroid?.coordinates?.[1];
      const lon = spot.lon ?? spot.centroid?.coordinates?.[0];
      if (lat && lon) {
        const circle = L.circle([lat, lon], {
          color: '#ef4444',
          fillColor: '#dc2626',
          fillOpacity: 0.22,
          radius: spot.radius_meters || 5000,
          weight: 2,
          dashArray: '5, 5',
        });

        circle.bindPopup(`
          <div style="font-family: sans-serif; min-width: 170px;">
            <b style="color: #ef4444; font-size: 13px;">🚨 ${(spot.disease || 'CROP RISK').toUpperCase()} HOTSPOT</b><br/>
            <hr style="margin: 4px 0; border: 0; border-top: 1px solid #ddd;"/>
            <b>Risk Score:</b> ${Math.round((spot.risk_score || 0.8) * 100)}%<br/>
            <b>Radius:</b> ${((spot.radius_meters || 5000) / 1000).toFixed(1)} km<br/>
            <b>Observations:</b> ${spot.cases || spot.observation_count || 1}
          </div>
        `);
        clusters.addLayer(circle);
      }
    });

    // 2. Render Observations
    observations.forEach((obs) => {
      const lat = obs.lat ?? obs.latitude ?? obs.location?.coordinates?.[1];
      const lon = obs.lon ?? obs.longitude ?? obs.location?.coordinates?.[0];
      if (lat && lon) {
        const isSevere = obs.severity === 'Severe' || obs.severity === 'HIGH' || obs.severity === 'high';
        const color = isSevere ? '#ef4444' : '#10b981';

        const marker = L.circleMarker([lat, lon], {
          radius: 6.5,
          fillColor: color,
          color: '#ffffff',
          weight: 2,
          fillOpacity: 0.9,
        });

        marker.bindPopup(`
          <div style="font-family: sans-serif; min-width: 150px;">
            <b style="font-size: 13px;">${obs.id || 'Observation'}</b><br/>
            <span style="font-size: 12px; color: ${color}; font-weight: bold;">${obs.diagnosis || obs.disease || 'Observation'}</span><br/>
            <span style="font-size: 11px; color: #888;">Severity: ${obs.severity || 'Normal'}</span><br/>
            <span style="font-size: 11px; color: #888;">Confidence: ${Math.round((obs.confidence <= 1.0 ? obs.confidence * 100 : obs.confidence) || 90)}%</span>
          </div>
        `);
        markers.addLayer(marker);
      }
    });

  }, [observations, hotspots]);


  return (
    <div className="bg-slate-950 border border-slate-800 rounded-xl overflow-hidden flex flex-col h-full relative select-none">
      {/* Header */}
      <div className="px-3.5 py-2 border-b border-slate-800 flex justify-between items-center bg-slate-900/90 z-10">
        <div className="flex items-center gap-2">
          <span className="text-emerald-400">📍</span>
          <span className="text-[11px] font-bold text-slate-200 uppercase tracking-wider">
            GIS Geospatial Leaflet Analysis
          </span>
          <span className="bg-indigo-950/80 text-indigo-300 border border-indigo-500/30 text-[9px] font-semibold px-2 py-0.5 rounded">
            PostGIS DBSCAN Engine
          </span>
        </div>
        <span className="text-[10px] font-mono text-emerald-400">● LIVE SYNC</span>
      </div>

      {/* Map Canvas */}
      <div className="relative flex-1 min-h-[420px] bg-slate-950">
        {/* Layer HUD */}
        <div className="absolute top-3 left-3 flex gap-1.5 z-[1000]">
          <button
            type="button"
            onClick={() => toggleLayer('clusters')}
            className={`text-[10px] font-bold px-2.5 py-1 rounded backdrop-blur border transition-all ${
              activeLayers.clusters
                ? 'bg-red-600 text-white border-red-400 shadow-md shadow-red-900/40'
                : 'bg-slate-900/80 text-slate-400 border-slate-700 hover:text-slate-200'
            }`}
          >
            🎯 PostGIS Clusters
          </button>
          <button
            type="button"
            onClick={() => toggleLayer('markers')}
            className={`text-[10px] font-bold px-2.5 py-1 rounded backdrop-blur border transition-all ${
              activeLayers.markers
                ? 'bg-emerald-600 text-white border-emerald-400 shadow-md shadow-emerald-900/40'
                : 'bg-slate-900/80 text-slate-400 border-slate-700 hover:text-slate-200'
            }`}
          >
            📍 Observations
          </button>
        </div>

        {/* Leaflet DOM container */}
        <div ref={mapContainerRef} className="w-full h-full min-h-[420px]" />
      </div>
    </div>
  );
};

export default HotspotMap;
