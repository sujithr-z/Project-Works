import React from 'react';
import { Wallet, TrendingUp, ShieldAlert, Award, Dices, ArrowRight } from 'lucide-react';

const PLAYER_COLORS = ['#8b5cf6', '#ec4899', '#22c55e', '#06b6d4', '#f59e0b', '#ef4444'];

export default function PlayerDashboard({
  game,
  currentPlayer,
  myPlayer,
  onRollDice,
  onEndTurn,
  activeTab,
  setActiveTab
}) {
  const isMyTurn = currentPlayer && myPlayer && currentPlayer.id === myPlayer.id;

  return (
    <div className="flex flex-col gap-4">
      {/* Right Sidebar Player List matching Image 1 */}
      <div className="richup-panel p-4 flex flex-col gap-3">
        <h3 className="text-xs font-extrabold uppercase tracking-wider text-slate-400">Players ({game.players.length})</h3>

        <div className="flex flex-col gap-2">
          {game.players.map((p, idx) => {
            const isTurn = idx === game.current_turn_index;
            const pColor = PLAYER_COLORS[idx % PLAYER_COLORS.length];

            return (
              <div
                key={p.id}
                className={`p-2.5 rounded-xl border transition-all flex items-center justify-between ${
                  isTurn
                    ? 'bg-purple-900/40 border-purple-500/60 shadow-lg shadow-purple-900/30'
                    : 'bg-[#140f21] border-purple-900/20'
                }`}
              >
                <div className="flex items-center gap-2.5">
                  <div
                    className="w-3.5 h-3.5 rounded-full border border-white shadow-sm"
                    style={{ backgroundColor: pColor }}
                  />
                  <span className="text-xs font-bold text-white">{p.username}</span>
                  {p.is_ai && <span className="text-[10px] text-purple-400">🤖</span>}
                </div>

                <div className="text-right">
                  <div className="text-xs font-extrabold text-emerald-400 mono">${Math.round(p.cash)}</div>
                  <div className="text-[10px] text-purple-300 mono">NW: ${Math.round(p.net_worth)}</div>
                </div>
              </div>
            );
          })}
        </div>

        {/* Action Controls */}
        <div className="grid grid-cols-2 gap-2 mt-2">
          <button
            onClick={onRollDice}
            disabled={!isMyTurn || game.status !== 'IN_PROGRESS'}
            className="btn-richup-primary py-2.5 text-xs font-bold"
          >
            <span>🎲 Roll Dice</span>
          </button>

          <button
            onClick={onEndTurn}
            disabled={!isMyTurn || game.status !== 'IN_PROGRESS'}
            className="btn-richup-secondary py-2.5 text-xs font-bold flex items-center justify-center gap-1"
          >
            <span>End Turn</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Financial Overview Metrics */}
      <div className="grid grid-cols-2 gap-2.5">
        <div className="richup-panel p-3 flex flex-col justify-between">
          <span className="text-[10px] text-slate-400 uppercase font-bold">Cash Balance</span>
          <div className="text-base font-extrabold text-emerald-400 mono mt-1">
            ${myPlayer?.cash?.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) || '0.00'}
          </div>
        </div>

        <div className="richup-panel p-3 flex flex-col justify-between">
          <span className="text-[10px] text-slate-400 uppercase font-bold">Total Assets</span>
          <div className="text-base font-extrabold text-purple-300 mono mt-1">
            ${myPlayer?.total_assets?.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) || '0.00'}
          </div>
        </div>

        <div className="richup-panel p-3 flex flex-col justify-between">
          <span className="text-[10px] text-slate-400 uppercase font-bold">Liabilities</span>
          <div className="text-base font-extrabold text-rose-400 mono mt-1">
            ${myPlayer?.total_liabilities?.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) || '0.00'}
          </div>
        </div>

        <div className="richup-panel p-3 flex flex-col justify-between border-purple-500/40">
          <span className="text-[10px] text-slate-400 uppercase font-bold">Net Worth</span>
          <div className="text-base font-extrabold text-cyan-300 mono mt-1">
            ${myPlayer?.net_worth?.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) || '0.00'}
          </div>
        </div>
      </div>

      {/* Navigation Pills */}
      <div className="grid grid-cols-4 gap-1.5 bg-[#140f21] p-1.5 rounded-xl border border-purple-900/30 text-xs font-bold">
        {[
          { id: 'portfolio', label: '🏡 Props' },
          { id: 'banking', label: '🏦 Bank' },
          { id: 'market', label: '📈 Market' },
          { id: 'ledger', label: '📜 Audit' }
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`py-1.5 px-2 rounded-lg text-[11px] transition-all ${
              activeTab === tab.id
                ? 'bg-purple-600 text-white shadow-md'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>
    </div>
  );
}
