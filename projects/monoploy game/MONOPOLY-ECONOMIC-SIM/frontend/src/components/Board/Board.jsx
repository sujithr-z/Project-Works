import React from 'react';
import { Plane, Droplets, Zap, HelpCircle, Gift, Skull, Flag, Dices, ArrowRight } from 'lucide-react';

const GROUP_COLORS = {
  'Brown': '#a16207',
  'Light Blue': '#38bdf8',
  'Pink': '#f472b6',
  'Orange': '#fb923c',
  'Red': '#f87171',
  'Yellow': '#facc15',
  'Green': '#4ade80',
  'Dark Blue': '#60a5fa',
  'Railroad': '#94a3b8',
  'Utility': '#a855f7',
  'SPECIAL': '#334155'
};

const PLAYER_COLORS = ['#8b5cf6', '#ec4899', '#22c55e', '#06b6d4', '#f59e0b', '#ef4444'];

export function getGridPosition(index) {
  if (index === 0) return { gridRow: 11, gridColumn: 11, side: 'bottom' };
  if (index >= 1 && index <= 9) return { gridRow: 11, gridColumn: 11 - index, side: 'bottom' };
  if (index === 10) return { gridRow: 11, gridColumn: 1, side: 'left' };
  if (index >= 11 && index <= 19) return { gridRow: 11 - (index - 10), gridColumn: 1, side: 'left' };
  if (index === 20) return { gridRow: 1, gridColumn: 1, side: 'top' };
  if (index >= 21 && index <= 29) return { gridRow: 1, gridColumn: 1 + (index - 20), side: 'top' };
  if (index === 30) return { gridRow: 1, gridColumn: 11, side: 'right' };
  if (index >= 31 && index <= 39) return { gridRow: 1 + (index - 30), gridColumn: 11, side: 'right' };
  return { gridRow: 1, gridColumn: 1, side: 'top' };
}

export default function Board({ properties, players, onSelectTile, currentTurnIndex, diceRoll, lastActionMessage }) {
  const activePlayer = players[currentTurnIndex];

  const getTileIcon = (tile) => {
    if (tile.tile_type === 'RAILROAD') return <Plane className="w-3.5 h-3.5 text-purple-300" />;
    if (tile.tile_type === 'UTILITY') return tile.name.includes('Water') ? <Droplets className="w-3.5 h-3.5 text-cyan-300" /> : <Zap className="w-3.5 h-3.5 text-yellow-300" />;
    if (tile.tile_type === 'CHANCE') return <HelpCircle className="w-3.5 h-3.5 text-pink-400" />;
    if (tile.tile_type === 'TAX') return <Gift className="w-3.5 h-3.5 text-amber-400" />;
    return null;
  };

  return (
    <div className="richup-board-container">
      {/* Board Center Area matching Image 1 */}
      <div className="richup-board-center">
        {/* Top title / status in board center */}
        <div className="text-center mt-2">
          <span className="text-[11px] font-bold uppercase tracking-wider text-purple-400">Economic Board</span>
        </div>

        {/* 3D Dice Display in Board Center */}
        <div className="flex flex-col items-center gap-3 my-auto">
          <div className="flex items-center gap-4">
            <div className="dice-3d transform -rotate-6">
              {diceRoll && diceRoll[0] > 0 ? diceRoll[0] : 3}
            </div>
            <div className="dice-3d transform rotate-6">
              {diceRoll && diceRoll[1] > 0 ? diceRoll[1] : 2}
            </div>
          </div>

          {activePlayer && (
            <div className="flex items-center gap-2 bg-[#1b152b] px-4 py-1.5 rounded-full border border-purple-900/40 text-xs text-purple-200 font-semibold shadow-md">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-ping" />
              <span>🎯 {activePlayer.username} is playing...</span>
            </div>
          )}
        </div>

        {/* Center Live Event Stream Log */}
        <div className="w-full bg-[#120e1d]/90 p-3 rounded-xl border border-purple-900/30 text-[11px] text-slate-300 max-h-36 overflow-y-auto flex flex-col gap-1">
          <div className="flex items-center gap-1.5 text-purple-400 font-bold mb-1 border-b border-purple-900/40 pb-1">
            <span>📜 Live Audit Stream</span>
          </div>
          {lastActionMessage ? (
            <div className="text-purple-200">{lastActionMessage}</div>
          ) : (
            <div className="text-slate-500 italic">Game in progress... Roll dice to start round!</div>
          )}
        </div>
      </div>

      {/* 40 Board Tiles */}
      {properties.map((prop) => {
        const gridPos = getGridPosition(prop.id);
        const groupColor = GROUP_COLORS[prop.group] || '#334155';
        const occupants = players.filter(p => p.position === prop.id);
        const owner = players.find(p => p.id === prop.owner_id);
        const ownerIdx = owner ? players.findIndex(p => p.id === owner.id) : -1;
        const icon = getTileIcon(prop);

        // Special Corner Tiles
        if (prop.id === 0) {
          return (
            <div
              key={prop.id}
              onClick={() => onSelectTile(prop)}
              className="richup-tile bg-gradient-to-br from-emerald-500 to-green-700 text-white flex flex-col justify-between p-2 shadow-lg"
              style={{ gridRow: gridPos.gridRow, gridColumn: gridPos.gridColumn }}
            >
              <div className="text-base font-black tracking-wider flex items-center gap-1">
                <span>GO</span>
                <ArrowRight className="w-4 h-4 stroke-[3]" />
              </div>
              <span className="text-[9px] font-bold opacity-90">$200 Salary</span>
            </div>
          );
        }

        if (prop.id === 30) {
          return (
            <div
              key={prop.id}
              onClick={() => onSelectTile(prop)}
              className="richup-tile bg-purple-950/90 text-purple-200 flex flex-col justify-between p-2 border border-purple-700/50"
              style={{ gridRow: gridPos.gridRow, gridColumn: gridPos.gridColumn }}
            >
              <Skull className="w-5 h-5 text-purple-400" />
              <span className="text-[9px] font-bold leading-tight">Go to Jail</span>
            </div>
          );
        }

        return (
          <div
            key={prop.id}
            onClick={() => onSelectTile(prop)}
            className="richup-tile"
            style={{
              gridRow: gridPos.gridRow,
              gridColumn: gridPos.gridColumn
            }}
          >
            {/* Outward Pill Color Cap */}
            {prop.tile_type === 'PROPERTY' && gridPos.side === 'bottom' && (
              <div className="tile-pill-bottom" style={{ backgroundColor: groupColor }} />
            )}
            {prop.tile_type === 'PROPERTY' && gridPos.side === 'top' && (
              <div className="tile-pill-top" style={{ backgroundColor: groupColor }} />
            )}
            {prop.tile_type === 'PROPERTY' && gridPos.side === 'left' && (
              <div className="tile-pill-left" style={{ backgroundColor: groupColor }} />
            )}
            {prop.tile_type === 'PROPERTY' && gridPos.side === 'right' && (
              <div className="tile-pill-right" style={{ backgroundColor: groupColor }} />
            )}

            <div className="flex-1 flex flex-col justify-between p-0.5">
              <div className="flex items-center justify-between">
                <span className="font-bold text-[8px] text-slate-200 leading-tight truncate">
                  {prop.name}
                </span>
                {icon}
              </div>

              {prop.current_market_value > 0 && (
                <span className="mono text-[8px] text-purple-300 font-bold">
                  ${Math.round(prop.current_market_value)}
                </span>
              )}
            </div>

            {/* Owner Flag Pill */}
            {owner && (
              <div
                className="absolute top-0.5 right-0.5 w-2.5 h-2.5 rounded-full border border-black shadow"
                style={{ backgroundColor: PLAYER_COLORS[ownerIdx % PLAYER_COLORS.length] }}
                title={`Owned by ${owner.username}`}
              />
            )}

            {/* Player Avatars resting on tile */}
            {occupants.length > 0 && (
              <div className="flex flex-wrap gap-0.5 mt-0.5 justify-center">
                {occupants.map((occ) => {
                  const pIdx = players.findIndex(p => p.id === occ.id);
                  return (
                    <div
                      key={occ.id}
                      className="w-3.5 h-3.5 rounded-full border border-white shadow-md flex items-center justify-center text-[7px] font-black text-white"
                      style={{ backgroundColor: PLAYER_COLORS[pIdx % PLAYER_COLORS.length] }}
                      title={occ.username}
                    >
                      {occ.username[0].toUpperCase()}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
