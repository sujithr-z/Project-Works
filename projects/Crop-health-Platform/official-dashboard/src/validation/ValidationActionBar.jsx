import React, { useState, useEffect } from 'react';

const ValidationActionBar = ({ observation, onSubmitDecision }) => {
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (observation) {
      setNotes(
        observation.expert_notes ||
          `${observation.disease || 'Disease'} confirmed via biological inspection. Apply localized copper hydroxide spray.`
      );
    }
  }, [observation]);

  const handleAction = async (decision) => {
    if (!observation) return;
    setSubmitting(true);
    try {
      if (onSubmitDecision) {
        await onSubmitDecision({
          observation_id: observation.observation_id || observation.id,
          decision,
          expert_name: 'Dr. Ananya Sharma (Lead Pathologist)',
          expert_notes: notes,
        });
      }
    } finally {
      setSubmitting(false);
    }
  };

  if (!observation) return null;

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
      <div className="text-xs font-bold text-slate-200 uppercase tracking-wider">
        Pathologist Decision & Agronomic Advisory
      </div>

      <div className="space-y-1.5">
        <label className="text-[11px] text-slate-400 block font-medium">
          Official Agronomic Guidance Instructions:
        </label>
        <textarea
          rows={3}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          disabled={submitting}
          placeholder="Enter biological confirmation notes or specific treatment guidance..."
          className="w-full bg-slate-950 border border-slate-700 rounded-lg p-2.5 text-xs text-slate-200 placeholder-slate-500 focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 outline-none resize-none font-sans"
        />
      </div>

      <div className="grid grid-cols-2 gap-2 pt-1">
        <button
          type="button"
          onClick={() => handleAction('CONFIRM')}
          disabled={submitting}
          className="bg-emerald-600 hover:bg-emerald-500 text-white py-2.5 px-3 rounded-lg text-xs font-bold transition flex items-center justify-center gap-1.5 shadow-md shadow-emerald-950 disabled:opacity-50"
        >
          <span>✓</span> CONFIRM OUTBREAK
        </button>

        <button
          type="button"
          onClick={() => handleAction('REJECT')}
          disabled={submitting}
          className="bg-red-600 hover:bg-red-500 text-white py-2.5 px-3 rounded-lg text-xs font-bold transition flex items-center justify-center gap-1.5 shadow-md shadow-red-950 disabled:opacity-50"
        >
          <span>✕</span> REJECT / DISMISS
        </button>
      </div>
    </div>
  );
};

export default ValidationActionBar;
