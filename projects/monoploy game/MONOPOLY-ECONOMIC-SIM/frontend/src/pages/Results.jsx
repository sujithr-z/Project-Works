import React from 'react';
import { Trophy, Award, DollarSign, ArrowRight } from 'lucide-react';

export default function Results({ game, onPlayAgain }) {
  // Sort players by verified net worth descending
  const sortedPlayers = [...game.players].sort((a, b) => b.net_worth - a.net_worth);
  const winner = sortedPlayers[0];

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-md flex items-center justify-center p-4">
      <div className="glass-panel-glow max-w-2xl w-full p-8 flex flex-col gap-6 text-center animate-in fade-in zoom-in duration-300">
        {/* Winner Banner */}
        <div className="flex flex-col items-center gap-3">
          <div className="w-16 h-16 rounded-full bg-gradient-to-tr from-amber-400 to-yellow-200 flex items-center justify-center text-slate-950 shadow-xl shadow-amber-500/20 animate-bounce">
            <Trophy className="w-8 h-8" />
          </div>
          <h2 className="text-3xl font-extrabold text-white">Simulation Completed!</h2>
          <p className="text-sm text-slate-400">
            Winner verified by highest total <span className="text-cyan-300 font-bold">Net Worth</span> (Assets - Liabilities).
          </p>
        </div>

        <div className="bg-slate-900/90 p-4 rounded-2xl border border-amber-500/40 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Award className="w-8 h-8 text-amber-400" />
            <div className="text-left">
              <span className="text-xs text-amber-300 font-bold uppercase tracking-wider">Champion Architect</span>
              <div className="text-xl font-black text-white">{winner.username}</div>
            </div>
          </div>

          <div className="text-right">
            <span className="text-xs text-slate-400 block">Verified Net Worth</span>
            <div className="text-2xl font-black bg-gradient-to-r from-amber-300 to-yellow-400 bg-clip-text text-transparent mono">
              ${winner.net_worth.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </div>
          </div>
        </div>

        {/* Final Net Worth Leaderboard Table */}
        <div className="overflow-x-auto text-left">
          <table className="w-full text-xs text-slate-300">
            <thead className="bg-slate-900 text-slate-400 uppercase text-[10px]">
              <tr>
                <th className="p-3">Rank</th>
                <th className="p-3">Player</th>
                <th className="p-3 text-right">Cash</th>
                <th className="p-3 text-right">Assets</th>
                <th className="p-3 text-right">Liabilities</th>
                <th className="p-3 text-right">Net Worth</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {sortedPlayers.map((p, rank) => (
                <tr key={p.id} className={rank === 0 ? 'bg-amber-500/10 font-bold' : ''}>
                  <td className="p-3 mono font-bold">#{rank + 1}</td>
                  <td className="p-3 font-semibold text-white">{p.username}</td>
                  <td className="p-3 text-right mono text-emerald-400">${p.cash.toFixed(2)}</td>
                  <td className="p-3 text-right mono text-cyan-300">${p.total_assets.toFixed(2)}</td>
                  <td className="p-3 text-right mono text-rose-400">${p.total_liabilities.toFixed(2)}</td>
                  <td className="p-3 text-right mono font-extrabold text-amber-300">${p.net_worth.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <button
          onClick={onPlayAgain}
          className="btn-primary py-3 text-sm font-bold mt-2"
        >
          Return to Lobby & Play Again
        </button>
      </div>
    </div>
  );
}
