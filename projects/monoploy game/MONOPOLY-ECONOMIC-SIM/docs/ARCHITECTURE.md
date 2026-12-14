# Monopoly Economic Simulation - System Architecture

## Architecture Overview

The system follows a **Server-Authoritative** pattern to ensure game rules, financial ledger entries, debt calculations, dynamic market prices, and victory conditions cannot be tampered with by clients.

```text
                                ONLINE CLIENT (Browser / React)
                                               │
                                      HTTP / WebSockets
                                               │
                                               ▼
                                 FastAPI GAME SERVER (Python 3.13)
                                               │
                       ┌───────────────────────┴───────────────────────┐
                       │                                               │
                       ▼                                               ▼
               GAME ENGINE STATE MACHINE                       ECONOMIC & MARKET ENGINE
         (Turns, Movement, Auctions, Trades)                (Regimes, Rates, Inflation, Stocks/Bonds)
                       │                                               │
                       └───────────────────────┬───────────────────────┘
                                               │
                                               ▼
                                   DOUBLE-ENTRY LEDGER & BANKING
                                   (LTV Loans, Mortgages, Net Worth)
                                               │
                                               ▼
                                    POSTGRESQL / SQLITE DB
```

## Core Subsystems

1. **Game State Engine (`app/game/game_engine.py`)**:
   - Manages player lobbies, turn sequencing, dice roll validation, board tile movements, salary collection on passing GO, tile landing triggers, and AI bot agent decision-making.

2. **Accounting Ledger (`app/accounting/ledger.py`)**:
   - Maintains real-time auditability of all transactions (`PROPERTY_PURCHASE`, `RENT_PAYMENT`, `LOAN_DISBURSEMENT`, `LOAN_REPAYMENT`, `INTEREST_PAYMENT`, `MORTGAGE`, `STOCK_PURCHASE`, `TAX_PAYMENT`, etc.).
   - Recalculates total assets, liabilities, cash flow, and verified **Net Worth**:
     $$\text{Net Worth} = \text{Cash} + \text{Property Market Values} + \text{Stock Portfolio} + \text{Bonds} - \text{Total Liabilities}$$

3. **Banking Engine (`app/banking/bank.py`)**:
   - Enforces strict 70% Loan-to-Value (LTV) limits for commercial property loans.
   - Calculates variable interest rates based on central bank base rate + player risk premium.
   - Handles property mortgaging (50% liquidity payout) and unmortgaging (principal + 10% interest).

4. **Market Engine (`app/market/stock_market.py` & `bond_market.py`)**:
   - Simulates equity stocks across 6 sectors (Banking, Energy, Technology, Industrial, Consumer, Real Estate).
   - Simulates fixed-income 10-Year Government and Corporate AA bonds with price sensitivity to central bank interest rate changes.

5. **Economic Engine (`app/economy/economic_engine.py`)**:
   - Controls macro economic regime shifts (`RECOVERY` ➔ `EXPANSION` ➔ `BOOM` ➔ `INFLATION` ➔ `TIGHTENING` ➔ `RECESSION`).
   - Dynamically updates property valuations, rental rates, stock drifts, and inflation rates.
