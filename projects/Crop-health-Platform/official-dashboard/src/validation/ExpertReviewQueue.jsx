import React from 'react';

const ExpertReviewQueue = ({
  observations = [],
  selectedObservation = null,
  onSelectObservation,
  onRefresh,
}) => {
  const pendingCount = observations.filter(
    (o) => (o.validation_status || 'PENDING') === 'PENDING'
  ).length;

  const confirmedCount = observations.filter(
    (o) => (o.validation_status || 'PENDING') === 'CONFIRMED'
  ).length;

  return (
    <div className="space-y-4">
      {/* KPI Stats Cards */}
      <div className="grid grid-cols-3 gap-3">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
          <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
            Pending Reviews
          </div>
          <div className="text-2xl font-black text-amber-400 font-mono mt-1">
            {pendingCount}
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
          <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
            Confirmed Outbreaks
          </div>
          <div className="text-2xl font-black text-emerald-400 font-mono mt-1">
            {confirmedCount}
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
          <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
            Total Observations
          </div>
          <div className="text-2xl font-black text-slate-100 font-mono mt-1">
            {observations.length}
          </div>
        </div>
      </div>

      {/* Observation Queue Table Card */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-sm">
        <div className="px-4 py-3 border-b border-slate-800 flex justify-between items-center bg-slate-900/80">
          <span className="text-xs font-bold text-slate-200 uppercase tracking-wider">
            Live Pathology Intake Queue
          </span>
          <button
            type="button"
            onClick={onRefresh}
            className="text-[11px] font-semibold text-emerald-400 hover:text-emerald-300 bg-emerald-950/60 border border-emerald-500/30 px-2.5 py-1 rounded-md transition"
          >
            ↻ Refresh Queue
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-950 text-[10px] font-bold text-slate-400 uppercase tracking-wider border-b border-slate-800">
              <tr>
                <th className="py-2.5 px-3">Specimen</th>
                <th className="py-2.5 px-3">Obs ID</th>
                <th className="py-2.5 px-3">Farmer</th>
                <th className="py-2.5 px-3">Crop</th>
                <th className="py-2.5 px-3">YOLO Diagnosis</th>
                <th className="py-2.5 px-3">Accuracy</th>
                <th className="py-2.5 px-3">Status</th>
                <th className="py-2.5 px-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {observations.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-slate-500">
                    No active observations found in queue.
                  </td>
                </tr>
              ) : (
                observations.map((obs) => {
                  const isSelected = selectedObservation?.observation_id === obs.observation_id;
                  const status = (obs.validation_status || 'PENDING').toUpperCase();
                  const confPct = Math.round(
                    (obs.confidence <= 1.0 ? obs.confidence * 100 : obs.confidence) || 0
                  );

                  return (
                    <tr
                      key={obs.observation_id || obs.id}
                      onClick={() => onSelectObservation && onSelectObservation(obs)}
                      className={`cursor-pointer transition-colors ${
                        isSelected ? 'bg-emerald-950/40 border-l-2 border-emerald-400' : 'hover:bg-slate-800/40'
                      }`}
                    >
                      <td className="py-2 px-3">
                        <img
                          src={obs.thumbnail_url || obs.image_url || undefined}
                          alt="Thumbnail"
                          onError={(e) => {
                            e.target.onerror = null;
                            e.target.removeAttribute('src');
                          }}
                          className="w-9 h-9 rounded object-cover border border-slate-700 bg-slate-800"
                        />
                      </td>
                      <td className="py-2 px-3 font-mono font-bold text-slate-200">
                        {obs.observation_id || obs.id}
                      </td>
                      <td className="py-2 px-3">{obs.farmer_name || obs.farmer_id || 'Farmer'}</td>
                      <td className="py-2 px-3">{obs.crop || 'Tomato'}</td>
                      <td className="py-2 px-3 font-semibold text-amber-300">{obs.disease}</td>
                      <td className="py-2 px-3 font-mono">{confPct}%</td>
                      <td className="py-2 px-3">
                        <span
                          className={`text-[9px] font-bold px-2 py-0.5 rounded uppercase tracking-wider ${
                            status === 'CONFIRMED'
                              ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                              : status === 'REJECTED'
                              ? 'bg-red-500/20 text-red-400 border border-red-500/40'
                              : 'bg-amber-500/20 text-amber-400 border border-amber-500/40'
                          }`}
                        >
                          {status}
                        </span>
                      </td>
                      <td className="py-2 px-3 text-right">
                        <button
                          type="button"
                          className="text-[10px] font-bold text-emerald-400 hover:underline"
                        >
                          Inspect →
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default ExpertReviewQueue;
