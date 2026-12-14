import React from 'react';

const StatsPanel = ({ riskScore = 79, riskLevel = 'HIGH', factors = null }) => {
  const defaultFactors = factors || [
    { name: 'AI Confidence', val: '92.4%', pct: 92.4, color: 'bg-red-500' },
    { name: 'Detection count', val: '7 cases', pct: 70, color: 'bg-amber-500' },
    { name: 'Affected farmers', val: '5 farmers', pct: 50, color: 'bg-amber-500' },
    { name: 'Proximity', val: '1.58 km', pct: 80, color: 'bg-red-500' },
    { name: 'Humidity', val: '88%', pct: 88, color: 'bg-red-500' },
    { name: 'Temperature', val: '28.5°C', pct: 60, color: 'bg-amber-500' },
    { name: 'Wind speed', val: '7.4 km/h', pct: 30, color: 'bg-emerald-500' },
  ];

  // Semi-circle gauge calculation: dasharray is ~126
  const dashOffset = 125.7 - (125.7 * (riskScore / 100));

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden flex flex-col h-full">
      <div className="px-3.5 py-2.5 border-b border-slate-800 flex justify-between items-center bg-slate-900/80">
        <span className="text-[11px] font-bold text-slate-300 uppercase tracking-wider">
          Spatial Risk Analysis
        </span>
        <span className="text-[10px] font-mono text-emerald-400">PostGIS + Weather</span>
      </div>

      <div className="p-3.5 space-y-4 flex-1 flex flex-col justify-between">
        {/* Radial Semi-Circle Gauge */}
        <div className="flex flex-col items-center justify-center pt-1">
          <span className="text-[10px] font-semibold text-slate-400 uppercase tracking-widest mb-0.5">
            Geospatial Outbreak Risk
          </span>
          <div className="relative flex flex-col items-center justify-center">
            <svg width="120" height="60" viewBox="0 0 100 50" className="overflow-visible">
              <path
                d="M 10 45 A 35 35 0 0 1 90 45"
                stroke="#1e293b"
                strokeWidth="8"
                fill="none"
                strokeLinecap="round"
              />
              <path
                d="M 10 45 A 35 35 0 0 1 90 45"
                stroke={riskScore > 70 ? '#ef4444' : riskScore > 40 ? '#f59e0b' : '#10b981'}
                strokeWidth="8"
                fill="none"
                strokeLinecap="round"
                strokeDasharray="125.7"
                strokeDashoffset={dashOffset}
                className="transition-all duration-1000 ease-out"
              />
            </svg>
            <div className="absolute bottom-0 text-center">
              <span className="text-2xl font-black text-white">{riskScore}</span>
              <span className="text-xs text-slate-500 font-mono"> /100</span>
            </div>
          </div>
          <span
            className={`mt-2 text-[10px] font-bold px-3 py-0.5 rounded-full uppercase tracking-wider ${
              riskLevel === 'HIGH'
                ? 'bg-red-500/20 text-red-400 border border-red-500/40'
                : 'bg-amber-500/20 text-amber-400 border border-amber-500/40'
            }`}
          >
            {riskLevel} RISK SECTOR
          </span>
        </div>

        {/* Input Factors Breakdown */}
        <div className="space-y-2 border-t border-slate-800/80 pt-3">
          <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-1">
            Risk Factor Weights
          </div>
          {defaultFactors.map((f, i) => (
            <div key={i} className="space-y-0.5">
              <div className="flex justify-between text-[11px]">
                <span className="text-slate-400">{f.name}</span>
                <span className="font-semibold text-slate-200 font-mono">{f.val}</span>
              </div>
              <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${f.color}`}
                  style={{ width: `${f.pct}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default StatsPanel;
