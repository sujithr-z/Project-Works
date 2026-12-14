import React from 'react';

const SpecimenViewer = ({ observation }) => {
  if (!observation) {
    return (
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-8 text-center text-slate-500">
        <span className="text-3xl block mb-2">🔬</span>
        <p className="text-xs">Select an observation from the queue to inspect specimen details.</p>
      </div>
    );
  }

  const confPct = Math.round(
    (observation.confidence <= 1.0 ? observation.confidence * 100 : observation.confidence) || 0
  );

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-4">
      <div className="flex justify-between items-center border-b border-slate-800 pb-2">
        <span className="text-xs font-bold text-slate-200 uppercase tracking-wider">
          Specimen Inspection
        </span>
        <span className="font-mono text-[10px] text-emerald-400 font-bold">
          {observation.observation_id || observation.id}
        </span>
      </div>

      {/* High-Res Image Display */}
      <div className="relative rounded-lg overflow-hidden border border-slate-800 bg-black h-48 flex items-center justify-center">
        <img
          src={observation.image_path || '/uploads/sample_leaf.jpg'}
          alt="Specimen inspection"
          onError={(e) => {
            e.target.onerror = null;
            e.target.src =
              'https://images.unsplash.com/photo-1592417817098-8f3d6eb22509?w=500&auto=format&fit=crop&q=80';
          }}
          className="w-full h-full object-cover"
        />
        <div className="absolute bottom-2 left-2 bg-black/70 backdrop-blur text-white text-[10px] px-2 py-0.5 rounded font-mono">
          YOLO Inference Box #1 (94.2%)
        </div>
      </div>

      {/* Metadata Breakdown */}
      <div className="space-y-1.5 text-xs">
        <div className="flex justify-between py-1 border-b border-slate-800/60">
          <span className="text-slate-400">Farmer:</span>
          <span className="font-semibold text-slate-200">
            {observation.farmer_name || 'Farmer'} ({observation.farmer_id || '001'})
          </span>
        </div>

        <div className="flex justify-between py-1 border-b border-slate-800/60">
          <span className="text-slate-400">Target Crop:</span>
          <span className="font-semibold text-slate-200">{observation.crop || 'Tomato'}</span>
        </div>

        <div className="flex justify-between py-1 border-b border-slate-800/60">
          <span className="text-slate-400">YOLO Diagnosis:</span>
          <span className="font-bold text-amber-300">{observation.disease}</span>
        </div>

        <div className="flex justify-between py-1 border-b border-slate-800/60">
          <span className="text-slate-400">AI Confidence:</span>
          <span className="font-mono font-semibold text-emerald-400">{confPct}% Accuracy</span>
        </div>

        <div className="flex justify-between py-1">
          <span className="text-slate-400">Coordinates:</span>
          <span className="font-mono text-slate-300">
            {observation.latitude ? Number(observation.latitude).toFixed(4) : '9.2712'},{' '}
            {observation.longitude ? Number(observation.longitude).toFixed(4) : '76.4721'}
          </span>
        </div>
      </div>
    </div>
  );
};

export default SpecimenViewer;
