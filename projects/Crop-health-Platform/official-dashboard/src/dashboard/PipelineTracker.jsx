import React from 'react';

const STAGES = [
  { num: '01', label: 'Farmer App' },
  { num: '02', label: 'AI Detection' },
  { num: '03', label: 'Obs. DB' },
  { num: '04', label: 'Priority Filter' },
  { num: '05', label: 'Threshold' },
  { num: '06', label: 'GIS Analysis' },
  { num: '07', label: 'Weather' },
  { num: '08', label: 'Risk Score' },
  { num: '09', label: 'Verification' },
  { num: '10', label: 'Alert Decision' },
];

const PipelineTracker = ({ currentStage = 9 }) => {
  return (
    <div className="bg-slate-900 border-b border-slate-800 px-4 py-2.5">
      <div className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-1.5 flex items-center justify-between">
        <span>Disease Response Pipeline Tracking</span>
        <span className="text-emerald-400 font-mono text-[9px]">AUTONOMOUS ENGINE ACTIVE</span>
      </div>

      <div className="flex items-center gap-1 overflow-x-auto py-1 scrollbar-none">
        {STAGES.map((st, idx) => {
          const stageIndex = idx + 1;
          const isDone = stageIndex < currentStage;
          const isCurrent = stageIndex === currentStage;
          const isPending = stageIndex > currentStage;

          return (
            <React.Fragment key={st.num}>
              <div
                className={`flex flex-col items-center px-2.5 py-1 rounded-lg shrink-0 transition-all ${
                  isDone
                    ? 'bg-emerald-950/60 border border-emerald-500/30 text-emerald-400'
                    : isCurrent
                    ? 'bg-amber-950/80 border border-amber-500 text-amber-300 shadow-lg shadow-amber-900/20'
                    : 'bg-slate-800/40 border border-slate-800 text-slate-500'
                }`}
              >
                <span
                  className={`text-[9px] font-mono font-bold ${
                    isDone ? 'text-emerald-400' : isCurrent ? 'text-amber-400' : 'text-slate-600'
                  }`}
                >
                  {st.num}
                </span>
                <span className="text-[10px] font-semibold whitespace-nowrap">{st.label}</span>
              </div>

              {idx < STAGES.length - 1 && (
                <span className="text-slate-600 text-xs font-bold px-0.5 select-none">›</span>
              )}
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
};

export default PipelineTracker;
