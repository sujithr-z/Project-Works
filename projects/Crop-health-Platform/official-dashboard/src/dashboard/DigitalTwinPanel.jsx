import React from 'react';

const DigitalTwinPanel = ({ data = null }) => {
  const twin = data || {
    field_id: 'FIELD-001',
    crop: 'Tomato (Kerala Sector)',
    canopy_health_score: 72,
    leaf_wetness_duration_hours: 6.5,
    daily_infection_index: 0.84,
    outbreak_probability: 0.79,
    spore_dispersion_vector: 'NE 7.4 km/h',
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5 space-y-3">
      <div className="flex justify-between items-center border-b border-slate-800 pb-2">
        <div>
          <span className="text-[10px] font-mono text-emerald-400 font-semibold uppercase tracking-wider block">
            Digital Twin State
          </span>
          <h4 className="text-xs font-bold text-slate-100">{twin.crop}</h4>
        </div>
        <span className="bg-emerald-950 border border-emerald-500/40 text-emerald-400 text-[10px] font-mono font-bold px-2 py-0.5 rounded">
          {twin.field_id}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <div className="bg-slate-800/50 border border-slate-700/50 rounded-lg p-2 text-center">
          <span className="text-[10px] text-slate-400 block">Canopy Health</span>
          <span className="text-base font-bold text-emerald-400 font-mono">
            {twin.canopy_health_score}%
          </span>
        </div>
        <div className="bg-slate-800/50 border border-slate-700/50 rounded-lg p-2 text-center">
          <span className="text-[10px] text-slate-400 block">Leaf Wetness</span>
          <span className="text-base font-bold text-amber-400 font-mono">
            {twin.leaf_wetness_duration_hours} hrs
          </span>
        </div>
        <div className="bg-slate-800/50 border border-slate-700/50 rounded-lg p-2 text-center">
          <span className="text-[10px] text-slate-400 block">Infection Index</span>
          <span className="text-base font-bold text-red-400 font-mono">
            {twin.daily_infection_index}
          </span>
        </div>
        <div className="bg-slate-800/50 border border-slate-700/50 rounded-lg p-2 text-center">
          <span className="text-[10px] text-slate-400 block">Spore Dispersion</span>
          <span className="text-xs font-bold text-slate-200 font-mono mt-1 block truncate">
            {twin.spore_dispersion_vector}
          </span>
        </div>
      </div>
    </div>
  );
};

export default DigitalTwinPanel;
