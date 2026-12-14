import React from 'react';
import { Activity, Radio, Clock, AlertTriangle } from 'lucide-react';

export default function EconomicDashboard({ economy, ledger, lastActionMessage }) {
  const regimeColors = {
    'RECOVERY': 'from-blue-500 to-indigo-600',
    'EXPANSION': 'from-cyan-500 to-blue-600',
    'BOOM': 'from-emerald-400 to-teal-600',
    'INFLATION': 'from-amber-400 to-orange-600',
    'TIGHTENING': 'from-rose-500 to-pink-600',
    'RECESSION': 'from-purple-600 to-slate-800'
  };

  return (
    <div className="flex flex-col gap-4">
      {/* Economic Regime & Central Bank Indicators */}
      <div className="glass-panel p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className={`w-12 h-12 rounded-2xl bg-gradient-to-br ${regimeColors[economy.regime] || 'from-cyan-500 to-blue-600'} flex items-center justify-center text-white font-black shadow-lg`}>
            <Activity className="w-6 h-6 animate-pulse" />
          </div>
          <div>
            <span className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Macro Economic Cycle</span>
            <div className="text-xl font-extrabold text-white flex items-center gap-2">
              <span>{economy.regime}</span>
              <span className="text-xs text-slate-400 font-normal">(Round Cycle #{economy.cycle_round})</span>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-6 text-xs">
          <div>
            <span className="text-slate-400 block">Central Bank Rate</span>
            <span className="text-base font-extrabold text-cyan-300 mono">{(economy.central_bank_rate * 100).toFixed(1)}%</span>
          </div>
          <div>
            <span className="text-slate-400 block">Inflation Rate</span>
            <span className="text-base font-extrabold text-amber-400 mono">{(economy.inflation_rate * 100).toFixed(1)}%</span>
          </div>
        </div>
      </div>

      {/* Action Ticker & Active Shocks */}
      {lastActionMessage && (
        <div className="bg-slate-900/90 border border-cyan-500/30 p-3 rounded-xl flex items-center gap-3 shadow-md">
          <Radio className="w-4 h-4 text-cyan-400 animate-ping flex-shrink-0" />
          <span className="text-xs text-cyan-200 font-medium">{lastActionMessage}</span>
        </div>
      )}

      {/* Audit & Transaction Ledger Feed */}
      <div className="glass-panel p-4 flex flex-col gap-3">
        <h3 className="text-sm font-bold text-slate-200 flex items-center gap-2">
          <Clock className="w-4 h-4 text-slate-400" />
          <span>Real-Time Audit Ledger</span>
        </h3>

        <div className="flex flex-col gap-2 max-h-60 overflow-y-auto">
          {ledger && ledger.length > 0 ? (
            ledger.slice().reverse().map((entry) => (
              <div key={entry.id} className="bg-slate-900/60 p-2.5 rounded-lg border border-slate-800/80 flex items-center justify-between text-xs">
                <div className="flex items-center gap-2">
                  <span className="text-[10px] text-slate-500 mono">{entry.timestamp}</span>
                  <span className="font-semibold text-slate-300">{entry.description}</span>
                </div>
                {entry.amount > 0 && (
                  <span className="font-bold text-emerald-400 mono">${entry.amount.toFixed(2)}</span>
                )}
              </div>
            ))
          ) : (
            <p className="text-xs text-slate-500 italic">No ledger entries recorded yet.</p>
          )}
        </div>
      </div>
    </div>
  );
}
