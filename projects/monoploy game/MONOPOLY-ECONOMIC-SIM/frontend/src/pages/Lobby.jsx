import React, { useState } from 'react';
import { Play, Plus, Globe, Dices, Plane, HelpCircle, Zap, Gift, Droplets, Coins } from 'lucide-react';

export default function Lobby({ onCreateGame, onJoinGame, onAddBot, onStartGame, activeGame, myPlayer }) {
  const [username, setUsername] = useState('');
  const [roomCode, setRoomCode] = useState('');
  const [maxRounds, setMaxRounds] = useState(30);

  return (
    <div className="min-h-screen flex flex-col justify-between items-center py-10 px-4 relative overflow-hidden bg-[#0d0b15]">
      {/* Top Header Bar */}
      <header className="w-full max-w-6xl flex justify-between items-center z-10">
        <div className="flex items-center gap-2">
          <Dices className="w-6 h-6 text-purple-400" />
          <span className="font-extrabold text-sm tracking-wider text-slate-200 uppercase">Monopoly Sim</span>
        </div>
        <div className="flex items-center gap-4 text-xs font-semibold text-slate-400">
          <span className="hover:text-purple-300 cursor-pointer">🛒 Store</span>
          <span className="hover:text-purple-300 cursor-pointer">🔑 Login</span>
        </div>
      </header>

      {/* Main Center Lobby Section matching Image 2 */}
      {!activeGame ? (
        <main className="w-full max-w-md flex flex-col items-center gap-6 my-auto z-10">
          {/* 3D Dice Icon & Logo */}
          <div className="flex flex-col items-center gap-2">
            <div className="w-20 h-20 bg-white rounded-2xl shadow-[0_15px_30px_rgba(0,0,0,0.6)] flex items-center justify-center text-slate-950 font-black text-4xl transform -rotate-6 border border-slate-200">
              🎲
            </div>
            <h1 className="text-4xl font-black text-white tracking-wider mt-2 uppercase">
              RICH<span className="text-purple-400">UP</span>.SIM
            </h1>
            <p className="text-sm font-medium text-slate-400">Rule the economy</p>
          </div>

          {/* Nickname Input & Play Button */}
          <div className="w-full flex flex-col gap-3">
            <input
              type="text"
              placeholder="Your nickname..."
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="richup-input text-center text-base"
            />

            <button
              onClick={() => {
                if (!username) return;
                if (roomCode) {
                  onJoinGame(roomCode, username);
                } else {
                  onCreateGame(username, maxRounds);
                }
              }}
              disabled={!username}
              className="btn-richup-primary w-full text-lg py-3.5"
            >
              <span>» Play</span>
            </button>
          </div>

          {/* Secondary Action Buttons */}
          <div className="w-full grid grid-cols-2 gap-3 mt-1">
            <button
              onClick={() => {
                const code = prompt('Enter Room Code:');
                if (code && username) onJoinGame(code, username);
              }}
              className="btn-richup-secondary flex items-center justify-center gap-2 text-xs"
            >
              <Globe className="w-4 h-4 text-purple-400" />
              <span>All rooms</span>
            </button>

            <button
              onClick={() => username && onCreateGame(username, maxRounds)}
              className="btn-richup-secondary flex items-center justify-center gap-2 text-xs"
            >
              <Plus className="w-4 h-4 text-purple-400" />
              <span>Create private game</span>
            </button>
          </div>
        </main>
      ) : (
        /* Active Lobby State */
        <main className="w-full max-w-lg richup-panel p-6 flex flex-col gap-6 my-auto z-10">
          <div className="flex items-center justify-between border-b border-purple-900/40 pb-4">
            <div>
              <h2 className="text-2xl font-black text-white">Lobby #{activeGame.game_id}</h2>
              <span className="text-xs text-slate-400">Status: <span className="text-purple-400 font-bold">{activeGame.status}</span></span>
            </div>

            <div className="flex items-center gap-3">
              <button onClick={onAddBot} className="btn-richup-secondary text-xs">
                + AI Bot
              </button>
              <button
                onClick={onStartGame}
                disabled={activeGame.players.length < 2}
                className="btn-richup-primary text-xs py-2 px-4"
              >
                » Start Game
              </button>
            </div>
          </div>

          <div>
            <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">Joined Players ({activeGame.players.length}/6)</h3>
            <div className="flex flex-col gap-2">
              {activeGame.players.map((p) => (
                <div key={p.id} className="bg-[#140f21] p-3 rounded-xl border border-purple-900/30 flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-8 h-8 rounded-full bg-purple-600/30 border border-purple-400 flex items-center justify-center font-bold text-purple-200 text-xs">
                      {p.username[0].toUpperCase()}
                    </div>
                    <div>
                      <div className="font-bold text-sm text-white">{p.username}</div>
                      <div className="text-[10px] text-slate-400">{p.is_ai ? '🤖 Bot' : '👤 Human'}</div>
                    </div>
                  </div>
                  <span className="text-[10px] font-bold text-emerald-400 bg-emerald-950/60 px-2 py-0.5 rounded-full border border-emerald-500/40">READY</span>
                </div>
              ))}
            </div>
          </div>
        </main>
      )}

      {/* Decorative Floating Icons across Bottom (matching Image 2) */}
      <div className="w-full max-w-4xl flex justify-around items-center opacity-30 pointer-events-none z-0 py-4">
        <Plane className="w-8 h-8 text-purple-400 animate-float-slow" />
        <Zap className="w-8 h-8 text-yellow-400 animate-float-fast" />
        <Gift className="w-10 h-10 text-orange-400 animate-float-slow" />
        <Droplets className="w-8 h-8 text-cyan-400 animate-float-fast" />
        <HelpCircle className="w-10 h-10 text-pink-400 animate-float-slow" />
        <Coins className="w-8 h-8 text-emerald-400 animate-float-fast" />
      </div>
    </div>
  );
}
