import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';

const ObservationCard = ({ observation }) => {
  const { t } = useTranslation();
  const [expanded, setExpanded] = useState(false);

  if (!observation) return null;

  const status = (observation.validation_status || observation.status || 'PENDING').toUpperCase();
  const isConfirmed = status === 'CONFIRMED' || status === 'VALIDATED';
  const isRejected = status === 'REJECTED';
  const isPending = !isConfirmed && !isRejected;

  const confidencePct = Math.round(
    (observation.confidence <= 1.0 ? observation.confidence * 100 : observation.confidence) || 0
  );

  const formattedDate = observation.submitted_at || observation.created_at || observation.timestamp
    ? new Date(observation.submitted_at || observation.created_at || observation.timestamp).toLocaleString([], {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      })
    : 'Recent';

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-3.5 shadow-sm space-y-3 transition-all hover:border-slate-300">
      <div className="flex gap-3 items-start">
        <img
          src={observation.thumbnail_url || observation.image_url || undefined}
          alt={observation.disease || 'Crop specimen'}
          onError={(e) => {
            e.target.onerror = null;
            e.target.removeAttribute('src');
          }}
          className="w-16 h-16 rounded-lg object-cover border border-slate-200 shrink-0 bg-slate-100"
        />

        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between gap-1">
            <h3 className="text-sm font-bold text-slate-900 truncate">
              {observation.disease || 'Unclassified Diagnosis'}
            </h3>
            <span
              className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider shrink-0 ${
                isConfirmed
                  ? 'bg-emerald-100 text-emerald-800'
                  : isRejected
                  ? 'bg-red-100 text-red-800'
                  : 'bg-amber-100 text-amber-800'
              }`}
            >
              {status}
            </span>
          </div>

          <div className="text-xs text-slate-500 mt-0.5">
            <span className="font-semibold text-slate-700">{observation.crop || 'Crop'}</span> · {confidencePct}% AI accuracy
          </div>

          <div className="text-[11px] text-slate-400 mt-1 flex items-center gap-2">
            <span>📅 {formattedDate}</span>
            {observation.severity && (
              <span className="font-semibold text-amber-700 bg-amber-50 px-1.5 py-0.2 rounded text-[10px]">
                {observation.severity}
              </span>
            )}
          </div>
        </div>
      </div>

      {/* Pathologist Expert Notes Callout */}
      {observation.expert_notes && (
        <div className="bg-teal-50 border border-teal-200/80 rounded-lg p-2.5 text-xs text-teal-900 flex gap-2 items-start">
          <span className="text-base shrink-0">🔬</span>
          <div>
            <span className="font-bold block text-[11px] text-teal-800 uppercase tracking-wide">
              {t('history.expertNotes') || 'Pathologist Verification'}
            </span>
            <p className="text-teal-950 mt-0.5 leading-relaxed">{observation.expert_notes}</p>
          </div>
        </div>
      )}

      {/* Expandable Precautions / Action steps */}
      {observation.precautions && observation.precautions.length > 0 && (
        <div className="border-t border-slate-100 pt-2">
          <button
            type="button"
            onClick={() => setExpanded(!expanded)}
            className="text-xs font-semibold text-emerald-700 hover:text-emerald-800 flex items-center justify-between w-full"
          >
            <span>🛡️ Recommended Precautions ({observation.precautions.length})</span>
            <span>{expanded ? '▲' : '▼'}</span>
          </button>

          {expanded && (
            <div className="mt-2 space-y-2">
              {observation.precautions.map((p, idx) => (
                <div key={idx} className="bg-slate-50 border border-slate-200 rounded-lg p-2.5 text-xs">
                  <div className="font-bold text-slate-800 flex items-center gap-1.5">
                    <span>{p.icon || '🌱'}</span>
                    <span>{p.title}</span>
                  </div>
                  <p className="text-slate-600 mt-1 leading-normal">{p.text}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default ObservationCard;
