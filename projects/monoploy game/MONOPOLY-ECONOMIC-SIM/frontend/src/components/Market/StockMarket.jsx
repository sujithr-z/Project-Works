import React, { useState } from 'react';
import { TrendingUp, TrendingDown, DollarSign } from 'lucide-react';

export default function StockMarket({ game, player, onBuyStock, onSellStock, onBuyBond, onSellBond }) {
  const [selectedStock, setSelectedStock] = useState(game.stocks[0]);
  const [selectedBond, setSelectedBond] = useState(game.bonds[0]);
  const [stockQty, setStockQty] = useState(1);
  const [bondQty, setBondQty] = useState(1);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
      {/* Stock Exchange */}
      <div className="glass-panel p-4 flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-bold text-white flex items-center gap-2">
            <span>📈 Equities Stock Market</span>
          </h3>
          <span className="text-xs text-slate-400">
            Regime: <span className="text-cyan-400 font-bold">{game.economy.regime}</span>
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-900/80 text-slate-400 uppercase text-[10px]">
              <tr>
                <th className="p-2">Symbol</th>
                <th className="p-2">Name</th>
                <th className="p-2">Sector</th>
                <th className="p-2 text-right">Price</th>
                <th className="p-2 text-right">Trend</th>
                <th className="p-2 text-center">Owned</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {game.stocks.map((stk) => {
                const isUp = stk.price >= (stk.previous_price || stk.price);
                const pct = stk.previous_price ? (((stk.price - stk.previous_price) / stk.previous_price) * 100).toFixed(1) : '0.0';
                const owned = player.stocks_owned[stk.symbol] || 0;

                return (
                  <tr
                    key={stk.symbol}
                    onClick={() => setSelectedStock(stk)}
                    className={`cursor-pointer hover:bg-slate-800/50 ${selectedStock.symbol === stk.symbol ? 'bg-cyan-500/10 border-l-2 border-cyan-400' : ''}`}
                  >
                    <td className="p-2 font-bold text-cyan-300 mono">{stk.symbol}</td>
                    <td className="p-2 font-medium">{stk.name}</td>
                    <td className="p-2 text-slate-400">{stk.sector}</td>
                    <td className="p-2 text-right font-bold mono">${stk.price.toFixed(2)}</td>
                    <td className={`p-2 text-right font-bold mono flex items-center justify-end gap-1 ${isUp ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {isUp ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
                      <span>{isUp ? `+${pct}%` : `${pct}%`}</span>
                    </td>
                    <td className="p-2 text-center font-bold text-cyan-400">{owned}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Stock Buy / Sell Control */}
        {selectedStock && (
          <div className="bg-slate-900/80 p-3 rounded-xl border border-slate-800 flex flex-wrap items-center justify-between gap-3 mt-2">
            <div>
              <span className="text-xs text-slate-400">Selected Stock:</span>
              <div className="font-bold text-sm text-white">{selectedStock.name} ({selectedStock.symbol})</div>
            </div>

            <div className="flex items-center gap-2">
              <input
                type="number"
                min="1"
                max="100"
                value={stockQty}
                onChange={(e) => setStockQty(Math.max(1, Number(e.target.value)))}
                className="w-16 bg-slate-950 border border-slate-700 rounded-lg px-2 py-1 text-center text-xs font-bold text-cyan-300"
              />
              <button
                onClick={() => onBuyStock(selectedStock.symbol, stockQty)}
                className="btn-primary text-xs py-1.5 px-3"
              >
                Buy (${(selectedStock.price * stockQty).toFixed(2)})
              </button>
              <button
                onClick={() => onSellStock(selectedStock.symbol, stockQty)}
                disabled={!player.stocks_owned[selectedStock.symbol]}
                className="btn-secondary text-xs py-1.5 px-3"
              >
                Sell
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Bond Market */}
      <div className="glass-panel p-4 flex flex-col gap-3">
        <h3 className="text-base font-bold text-white flex items-center gap-2">
          <span>🏛️ Fixed-Income Bond Market</span>
        </h3>
        <p className="text-xs text-slate-400">
          Government & Corporate Bonds. Bond prices move inversely with central bank interest rates.
        </p>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <tbody className="divide-y divide-slate-800">
              {game.bonds.map((bnd) => {
                const owned = player.bonds_owned[bnd.symbol] || 0;
                return (
                  <tr
                    key={bnd.symbol}
                    onClick={() => setSelectedBond(bnd)}
                    className={`cursor-pointer hover:bg-slate-800/50 ${selectedBond?.symbol === bnd.symbol ? 'bg-cyan-500/10 border-l-2 border-cyan-400' : ''}`}
                  >
                    <td className="p-3">
                      <div className="font-bold text-slate-200">{bnd.name}</div>
                      <div className="text-[10px] text-slate-400">{bnd.issuer} | Coupon: {(bnd.coupon_rate * 100).toFixed(1)}%</div>
                    </td>
                    <td className="p-3 text-right">
                      <div className="font-bold text-cyan-300 mono">${bnd.current_price.toFixed(2)}</div>
                      <div className="text-[10px] text-slate-400">Par: ${bnd.face_value}</div>
                    </td>
                    <td className="p-3 text-center">
                      <span className="badge badge-active">{owned} Units</span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Bond Control */}
        {selectedBond && (
          <div className="bg-slate-900/80 p-3 rounded-xl border border-slate-800 flex flex-wrap items-center justify-between gap-3 mt-auto">
            <div>
              <span className="text-xs text-slate-400">Selected Bond:</span>
              <div className="font-bold text-sm text-white">{selectedBond.symbol}</div>
            </div>

            <div className="flex items-center gap-2">
              <input
                type="number"
                min="1"
                max="50"
                value={bondQty}
                onChange={(e) => setBondQty(Math.max(1, Number(e.target.value)))}
                className="w-16 bg-slate-950 border border-slate-700 rounded-lg px-2 py-1 text-center text-xs font-bold text-cyan-300"
              />
              <button
                onClick={() => onBuyBond(selectedBond.symbol, bondQty)}
                className="btn-primary text-xs py-1.5 px-3"
              >
                Buy Bond
              </button>
              <button
                onClick={() => onSellBond(selectedBond.symbol, bondQty)}
                disabled={!player.bonds_owned[selectedBond.symbol]}
                className="btn-secondary text-xs py-1.5 px-3"
              >
                Sell Bond
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
