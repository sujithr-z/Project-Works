import React from 'react';
import { useTranslation } from 'react-i18next';

const AlertCard = ({ alert }) => {
  const { t } = useTranslation();

  if (!alert) return null;

  const actions = alert.actions || [
    { icon: '🚫', title: 'Isolate Crops', text: 'Do not move plant matter, tools or soil between infected fields.' },
    { icon: '🧴', title: 'Fungicide Treatment', text: 'Apply preventive organic spray (copper-based) to adjacent crops immediately.' },
    { icon: '👀', title: 'Continuous Inspection', text: 'Monitor leaves daily for lesions and upload photos to update agricultural officers.' }
  ];

  return (
    <div className="bg-red-50/90 border-2 border-red-500 rounded-2xl p-4 shadow-sm space-y-4">
      {/* Alert Header */}
      <div className="flex items-start justify-between gap-2 border-b border-red-200 pb-3">
        <div className="flex items-center gap-2">
          <span className="text-2xl animate-bounce">🚨</span>
          <div>
            <h3 className="text-sm font-black text-red-700 uppercase tracking-wider">
              {t('alerts.activeAlertTitle') || 'Urgent Disease Warning'}
            </h3>
            <span className="text-xs font-semibold text-slate-700">
              {alert.sector || 'Kerala Sector — North'}
            </span>
          </div>
        </div>
        <span className="bg-red-600 text-white text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider shrink-0">
          {alert.risk_label || alert.severity || 'HIGH RISK'}
        </span>
      </div>

      {/* Disease Detail Banner */}
      <div className="bg-white/80 rounded-xl p-3 border border-red-100 space-y-1.5">
        <div className="text-xs text-slate-500 font-medium">Outbreak Pathogen / Disease:</div>
        <div className="text-base font-bold text-slate-900">
          {alert.disease || 'Tomato Late Blight'}
        </div>
        <p className="text-xs text-slate-700 leading-relaxed">
          {alert.summary ||
            'Geospatial clustering analysis has detected a confirmed high concentration of this disease in your immediate agricultural sector.'}
        </p>
      </div>

      {/* Required Actions Checklist */}
      <div className="bg-white rounded-xl p-3.5 border border-red-100 shadow-sm space-y-2.5">
        <h4 className="text-xs font-bold text-slate-900 flex items-center gap-1.5">
          <span>🛡️</span>
          <span>{t('alerts.requiredActions') || 'Required Actions'}</span>
        </h4>

        <div className="space-y-2">
          {actions.map((act, i) => (
            <div key={i} className="flex gap-2.5 items-start text-xs text-slate-700">
              <span className="text-base shrink-0">{act.icon || '⚠️'}</span>
              <div className="leading-snug">
                <strong className="text-slate-900 font-semibold">{act.title}: </strong>
                <span>{act.text}</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default AlertCard;