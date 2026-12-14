import React, { useState, useEffect, useRef } from 'react';
import Board from '../components/Board/Board';
import PlayerDashboard from '../components/Dashboard/PlayerDashboard';
import LoanPanel from '../components/Banking/LoanPanel';
import StockMarket from '../components/Market/StockMarket';
import PropertyDetails from '../components/Property/PropertyDetails';
import EconomicDashboard from '../components/Economy/EconomicDashboard';
import Lobby from '../pages/Lobby';
import Results from '../pages/Results';
import { createGame, joinGame, addBot, startGame, sendAction, getGame } from '../services/api';

export default function App() {
  const [game, setGame] = useState(null);
  const [myPlayer, setMyPlayer] = useState(null);
  const [activeTab, setActiveTab] = useState('portfolio');
  const [selectedTile, setSelectedTile] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);

  const socketRef = useRef(null);

  // Connect WebSocket when game & myPlayer are active
  useEffect(() => {
    if (!game || !myPlayer) return;

    const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${wsProtocol}//${window.location.host}/ws/games/${game.game_id}/${myPlayer.id}`;
    
    const ws = new WebSocket(wsUrl);
    socketRef.current = ws;

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.type === 'GAME_STATE') {
          setGame(msg.data);
          // Sync myPlayer state
          const updatedMe = msg.data.players.find(p => p.id === myPlayer.id);
          if (updatedMe) setMyPlayer(updatedMe);
        }
      } catch (err) {
        console.error('WS Error:', err);
      }
    };

    return () => {
      ws.close();
    };
  }, [game?.game_id, myPlayer?.id]);

  const handleCreateGame = async (username, maxRounds) => {
    try {
      setErrorMsg(null);
      const res = await createGame(maxRounds);
      const joinRes = await joinGame(res.game_id, username);
      setGame(await getGame(res.game_id));
      setMyPlayer(joinRes.player);
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const handleJoinGame = async (gameId, username) => {
    try {
      setErrorMsg(null);
      const joinRes = await joinGame(gameId, username);
      setGame(await getGame(gameId));
      setMyPlayer(joinRes.player);
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const handleAddBot = async () => {
    if (!game) return;
    try {
      setErrorMsg(null);
      await addBot(game.game_id);
      setGame(await getGame(game.game_id));
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const handleStartGame = async () => {
    if (!game) return;
    try {
      setErrorMsg(null);
      const res = await startGame(game.game_id);
      setGame(res.game);
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const performAction = async (actionType, payload = {}) => {
    if (!game || !myPlayer) return;
    try {
      setErrorMsg(null);
      const res = await sendAction(game.game_id, myPlayer.id, actionType, payload);
      setGame(res.game);
      const updatedMe = res.game.players.find(p => p.id === myPlayer.id);
      if (updatedMe) setMyPlayer(updatedMe);
      
      // Notify websocket
      if (socketRef.current && socketRef.current.readyState === WebSocket.OPEN) {
        socketRef.current.send(JSON.stringify({ type: 'ACTION', actionType }));
      }
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const currentPlayer = game ? game.players[game.current_turn_index] : null;

  return (
    <div className="min-h-screen p-4 flex flex-col gap-4">
      {/* Top Application Header */}
      <header className="glass-panel p-3 px-6 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-r from-cyan-400 to-blue-500 flex items-center justify-center font-black text-slate-950 text-sm">
            EM
          </div>
          <span className="font-extrabold text-white tracking-wider text-sm">MONOPOLY ECONOMIC SIMULATION</span>
        </div>

        {game && (
          <div className="flex items-center gap-4 text-xs">
            <span className="text-slate-400">Room: <strong className="text-cyan-300 mono">#{game.game_id}</strong></span>
            <span className="text-slate-400">Round: <strong className="text-white mono">{game.current_round} / {game.max_rounds}</strong></span>
          </div>
        )}
      </header>

      {/* Error alert toast */}
      {errorMsg && (
        <div className="bg-rose-950/80 border border-rose-500/50 text-rose-200 text-xs p-3 rounded-xl flex justify-between items-center max-w-xl mx-auto w-full">
          <span>⚠️ {errorMsg}</span>
          <button onClick={() => setErrorMsg(null)} className="font-bold ml-4">✕</button>
        </div>
      )}

      {/* Main View rendering: Lobby or In-Game Board */}
      {!game || game.status === 'WAITING' ? (
        <Lobby
          onCreateGame={handleCreateGame}
          onJoinGame={handleJoinGame}
          onAddBot={handleAddBot}
          onStartGame={handleStartGame}
          activeGame={game}
          myPlayer={myPlayer}
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 max-w-7xl mx-auto w-full">
          {/* Left Column: Interactive Monopoly Board */}
          <div className="lg:col-span-7 flex justify-center items-start">
            <Board
              properties={game.properties}
              players={game.players}
              onSelectTile={(tile) => setSelectedTile(tile)}
              currentTurnIndex={game.current_turn_index}
              diceRoll={game.dice_roll}
            />
          </div>

          {/* Right Column: Financial Dashboard & Controls */}
          <div className="lg:col-span-5 flex flex-col gap-4">
            <PlayerDashboard
              game={game}
              currentPlayer={currentPlayer}
              myPlayer={myPlayer}
              onRollDice={() => performAction('roll_dice')}
              onEndTurn={() => performAction('end_turn')}
              activeTab={activeTab}
              setActiveTab={setActiveTab}
            />

            {/* Sub-tab view container */}
            <div className="flex-1">
              {activeTab === 'portfolio' && (
                <div className="glass-panel p-4 flex flex-col gap-3">
                  <h3 className="text-sm font-bold text-white">Your Real Estate Properties</h3>
                  <div className="flex flex-col gap-2 max-h-80 overflow-y-auto">
                    {game.properties
                      .filter(p => p.owner_id === myPlayer?.id)
                      .map(p => (
                        <div
                          key={p.id}
                          onClick={() => setSelectedTile(p)}
                          className="bg-slate-900/80 p-3 rounded-xl border border-slate-800 flex justify-between items-center cursor-pointer hover:border-cyan-400"
                        >
                          <div>
                            <div className="font-bold text-xs text-white">{p.name}</div>
                            <div className="text-[10px] text-slate-400">Level {p.development_level} Upgrade</div>
                          </div>
                          <div className="text-right">
                            <div className="text-xs font-bold text-cyan-300 mono">${p.current_market_value}</div>
                            <div className="text-[10px] text-emerald-400">Rent: ${p.current_rent}</div>
                          </div>
                        </div>
                      ))}
                    {game.properties.filter(p => p.owner_id === myPlayer?.id).length === 0 && (
                      <p className="text-xs text-slate-500 italic">You do not own any properties yet. Roll dice and acquire unowned tiles!</p>
                    )}
                  </div>
                </div>
              )}

              {activeTab === 'banking' && (
                <LoanPanel
                  game={game}
                  player={myPlayer}
                  onRequestLoan={(amount) => performAction('request_loan', { amount })}
                  onRepayLoan={(loan_id, amount) => performAction('repay_loan', { loan_id, amount })}
                  onMortgage={(property_id) => performAction('mortgage', { property_id })}
                  onUnmortgage={(property_id) => performAction('unmortgage', { property_id })}
                />
              )}

              {activeTab === 'market' && (
                <StockMarket
                  game={game}
                  player={myPlayer}
                  onBuyStock={(symbol, quantity) => performAction('buy_stock', { symbol, quantity })}
                  onSellStock={(symbol, quantity) => performAction('sell_stock', { symbol, quantity })}
                  onBuyBond={(symbol, quantity) => performAction('buy_bond', { symbol, quantity })}
                  onSellBond={(symbol, quantity) => performAction('sell_bond', { symbol, quantity })}
                />
              )}

              {activeTab === 'ledger' && (
                <EconomicDashboard
                  economy={game.economy}
                  ledger={game.ledger}
                  lastActionMessage={game.last_action_message}
                />
              )}
            </div>
          </div>
        </div>
      )}

      {/* Property detail inspector modal */}
      {selectedTile && (
        <PropertyDetails
          property={selectedTile}
          player={myPlayer}
          game={game}
          onClose={() => setSelectedTile(null)}
          onBuy={(property_id) => {
            performAction('buy_property', { property_id });
            setSelectedTile(null);
          }}
          onDevelop={(property_id) => {
            performAction('develop_property', { property_id });
            setSelectedTile(null);
          }}
        />
      )}

      {/* Winner Leaderboard modal */}
      {game && game.status === 'GAME_OVER' && (
        <Results
          game={game}
          onPlayAgain={() => {
            setGame(null);
            setMyPlayer(null);
          }}
        />
      )}
    </div>
  );
}
