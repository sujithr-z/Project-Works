import React, { useState } from 'react';

export default function LoanPanel({ game, player, onRequestLoan, onRepayLoan, onMortgage, onUnmortgage }) {
  const [loanAmount, setLoanAmount] = useState(500);

  const playerProperties = game.properties.filter(p => player.properties_owned.includes(p.id));
  const unmortgagedProperties = playerProperties.filter(p => !p.is_mortgaged);
  const mortgagedProperties = playerProperties.filter(p => p.is_mortgaged);

  // Maximum loan calculated at 70% LTV of unmortgaged properties
  const collateralValue = unmortgagedProperties.reduce((sum, p) => sum + p.current_market_value, 0);
  const maxAllowedLoan = Math.max(0, Math.round(collateralValue * 0.70));

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
      {/* Loan Application Box */}
      <div className="glass-panel p-4 flex flex-col gap-3">
        <h3 className="text-base font-bold text-white flex items-center gap-2">
          <span>🏦 Commercial Bank Financing</span>
        </h3>
        <p className="text-xs text-slate-400">
          Obtain liquid capital secured against your unmortgaged properties (Max 70% LTV).
        </p>

        <div className="bg-slate-900/80 p-3 rounded-xl border border-slate-800 flex flex-col gap-2">
          <div className="flex justify-between text-xs">
            <span className="text-slate-400">Eligible Collateral Value:</span>
            <span className="font-bold text-cyan-300 mono">${collateralValue.toLocaleString()}</span>
          </div>
          <div className="flex justify-between text-xs">
            <span className="text-slate-400">Max Loan Limit (70% LTV):</span>
            <span className="font-bold text-emerald-400 mono">${maxAllowedLoan.toLocaleString()}</span>
          </div>
          <div className="flex justify-between text-xs">
            <span className="text-slate-400">Base Interest Rate:</span>
            <span className="font-bold text-amber-400 mono">{(game.economy.central_bank_rate * 100).toFixed(1)}%</span>
          </div>
        </div>

        <div className="flex items-center gap-2 mt-2">
          <input
            type="number"
            min="50"
            max={maxAllowedLoan}
            step="50"
            value={loanAmount}
            onChange={(e) => setLoanAmount(Number(e.target.value))}
            className="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-sm text-cyan-300 mono font-bold focus:outline-none focus:border-cyan-400"
          />
          <button
            onClick={() => onRequestLoan(loanAmount)}
            disabled={maxAllowedLoan <= 0 || loanAmount > maxAllowedLoan}
            className="btn-primary text-xs"
          >
            Apply for Loan
          </button>
        </div>

        {/* Outstanding Loans */}
        <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider mt-4">Active Loan Liabilities</h4>
        {player.loans && player.loans.length > 0 ? (
          <div className="flex flex-col gap-2 max-h-40 overflow-y-auto">
            {player.loans.map((loan) => (
              <div key={loan.id} className="bg-slate-900/60 p-2.5 rounded-lg border border-slate-800 flex justify-between items-center text-xs">
                <div>
                  <div className="font-bold text-slate-200">Loan #{loan.id}</div>
                  <div className="text-[10px] text-slate-400">
                    Rate: {(loan.interest_rate * 100).toFixed(1)}% | Balance: <span className="text-rose-400 mono">${loan.remaining_balance.toFixed(2)}</span>
                  </div>
                </div>
                <button
                  onClick={() => onRepayLoan(loan.id, loan.remaining_balance)}
                  className="btn-secondary text-[10px] py-1 px-2"
                >
                  Pay Off
                </button>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-slate-500 italic">No active loan liabilities.</p>
        )}
      </div>

      {/* Mortgage & Liquidity Panel */}
      <div className="glass-panel p-4 flex flex-col gap-3">
        <h3 className="text-base font-bold text-white flex items-center gap-2">
          <span>📜 Property Mortgages</span>
        </h3>
        <p className="text-xs text-slate-400">
          Mortgage properties to receive instant 50% cash payout. Mortgaged properties collect no rent.
        </p>

        <div className="flex-1 overflow-y-auto max-h-80 flex flex-col gap-2">
          {playerProperties.length > 0 ? (
            playerProperties.map((prop) => {
              const payout = Math.round(prop.base_price * 0.50);
              const unmortgageCost = Math.round(prop.base_price * 0.55);

              return (
                <div key={prop.id} className="bg-slate-900/70 p-3 rounded-xl border border-slate-800 flex items-center justify-between gap-2">
                  <div>
                    <div className="font-bold text-sm text-slate-200">{prop.name}</div>
                    <div className="text-xs text-slate-400">
                      Market Value: <span className="text-cyan-300 mono">${prop.current_market_value}</span>
                    </div>
                  </div>

                  {prop.is_mortgaged ? (
                    <button
                      onClick={() => onUnmortgage(prop.id)}
                      className="btn-primary text-xs py-1.5 px-3"
                    >
                      Unmortgage (${unmortgageCost})
                    </button>
                  ) : (
                    <button
                      onClick={() => onMortgage(prop.id)}
                      className="btn-danger text-xs py-1.5 px-3"
                    >
                      Mortgage (+${payout})
                    </button>
                  )}
                </div>
              );
            })
          ) : (
            <p className="text-xs text-slate-500 italic">You currently own no properties to mortgage.</p>
          )}
        </div>
      </div>
    </div>
  );
}
