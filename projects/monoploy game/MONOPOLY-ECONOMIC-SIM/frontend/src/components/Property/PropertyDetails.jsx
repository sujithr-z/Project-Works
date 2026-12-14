import React from 'react';
import { Home, ArrowUpRight, DollarSign, X } from 'lucide-react';

export default function PropertyDetails({ property, player, game, onClose, onBuy, onDevelop }) {
  if (!property) return null;

  const isOwner = property.owner_id === player?.id;
  const ownerPlayer = game.players.find(p => p.id === property.owner_id);
  const devCost = Math.round(property.base_price * 0.50 * (1.0 + game.economy.inflation_rate));

  return (
    <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="glass-panel-glow max-w-md w-full p-6 relative flex flex-col gap-4 animate-in fade-in zoom-in duration-200">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-slate-400 hover:text-white p-1 rounded-lg"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-3 border-b border-slate-800 pb-3">
          <div className="w-12 h-12 rounded-2xl bg-cyan-500/20 border border-cyan-500/30 flex items-center justify-center text-cyan-400">
            <Home className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-white">{property.name}</h3>
            <span className="text-xs text-slate-400 font-semibold">{property.group} • Tile #{property.id}</span>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 text-xs">
          <div className="bg-slate-900/80 p-3 rounded-xl border border-slate-800">
            <span className="text-slate-400">Market Value</span>
            <div className="text-base font-extrabold text-cyan-300 mono mt-1">
              ${property.current_market_value?.toFixed(2)}
            </div>
          </div>

          <div className="bg-slate-900/80 p-3 rounded-xl border border-slate-800">
            <span className="text-slate-400">Base Rent</span>
            <div className="text-base font-extrabold text-emerald-400 mono mt-1">
              ${property.current_rent?.toFixed(2)}
            </div>
          </div>

          <div className="bg-slate-900/80 p-3 rounded-xl border border-slate-800">
            <span className="text-slate-400">Owner</span>
            <div className="text-sm font-bold text-white mt-1">
              {ownerPlayer ? ownerPlayer.username : 'Unowned Bank Asset'}
            </div>
          </div>

          <div className="bg-slate-900/80 p-3 rounded-xl border border-slate-800">
            <span className="text-slate-400">Development Level</span>
            <div className="text-sm font-bold text-amber-400 mt-1">
              Level {property.development_level} / 3
            </div>
          </div>
        </div>

        {/* Action Controls */}
        <div className="flex items-center gap-3 mt-2">
          {!property.owner_id && (
            <button
              onClick={() => onBuy(property.id)}
              disabled={player?.cash < property.current_market_value}
              className="btn-primary flex-1 text-sm py-2.5"
            >
              Purchase Property (${property.current_market_value?.toFixed(0)})
            </button>
          )}

          {isOwner && property.development_level < 3 && (
            <button
              onClick={() => onDevelop(property.id)}
              disabled={player?.cash < devCost}
              className="btn-primary flex-1 text-sm py-2.5"
            >
              Upgrade Level (+${devCost})
            </button>
          )}

          {isOwner && property.development_level === 3 && (
            <span className="text-xs text-emerald-400 font-bold bg-emerald-950/60 p-2.5 rounded-xl text-center w-full border border-emerald-500/30">
              Fully Developed High-Value Estate
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
