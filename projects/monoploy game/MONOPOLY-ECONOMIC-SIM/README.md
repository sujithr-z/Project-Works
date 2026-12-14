# Monopoly Economic Simulation

A browser-based multiplayer board game combining Monopoly-style gameplay with financial markets, commercial banking LTV loans, fixed-income bonds, stock trading, and dynamic macroeconomic cycles.

---

## 1. Project Overview

The **Monopoly Economic Simulation** moves beyond simple property purchase and rent collection. It simulates real-world financial decision-making:

- **Starting Cash**: $1,500.
- **Server Authoritative Engine**: All dice rolls, movements, property valuations, debt interest, stock prices, and net worth calculations are validated and executed by the backend.
- **Win Condition**: The game is won by the player with the highest verified **Net Worth** at the end of maximum rounds, not merely cash or property count.

$$\text{Net Worth} = \text{Cash} + \text{Property Market Value} + \text{Stocks} + \text{Bonds} - \text{Total Liabilities}$$

---

## 2. Game Concept & Core Loop

**Acquire → Finance → Develop → Trade → Invest → Manage Risk → Survive Economic Cycles → Build Net Worth**

1. **Board Navigation**: Roll dice, move around 40 board tiles, collect salary on passing GO ($200 $\times$ inflation multiplier).
2. **Commercial Bank LTV Loans**: Take out loans up to **70% LTV** of unmortgaged property market value. Variable interest rates adapt to central bank base rates and player credit risk.
3. **Property Mortgages**: Mortgaging properties yields 50% liquidity payout; unmortgaging costs principal + 10% interest.
4. **Stock Market**: Buy and sell shares across 6 equity sectors (`BANKING`, `ENERGY`, `TECHNOLOGY`, `INDUSTRIAL`, `CONSUMER`, `REAL_ESTATE`).
5. **Bond Market**: Fixed-income 10-Year Treasury & Corporate AA Bonds. Bond prices move inversely with central bank rate shifts.
6. **Macro Economic Cycles**: The game transitions through 6 macro regimes (`RECOVERY` ➔ `EXPANSION` ➔ `BOOM` ➔ `INFLATION` ➔ `TIGHTENING` ➔ `RECESSION`).

---

## 3. Architecture

```text
                           ONLINE MULTIPLAYER CLIENT
                                       │
                              HTTP REST & WebSockets
                                       │
                                       ▼
                       FastAPI GAME SERVER (Python 3.13)
                                       │
                 ┌─────────────────────┴─────────────────────┐
                 │                                           │
                 ▼                                           ▼
         GAME ENGINE STATE MACHINE                   ECONOMIC ENGINE
    (Lobby, Turns, Movement, AI Bots)               (Regimes, Rates, Inflation)
                 │                                           │
                 └─────────────────────┬─────────────────────┘
                                       │
                                       ▼
                         DOUBLE-ENTRY AUDIT LEDGER
                       (LTV Loans, Stocks, Net Worth)
                                       │
                                       ▼
                              POSTGRESQL / SQLITE
```

---

## 4. Technology Stack

- **Frontend**: React, TypeScript, Vite, Glassmorphism UI Design System, Lucide icons, WebSocket Client.
- **Backend**: Python 3.13, FastAPI, WebSockets, Pydantic v2, Pytest.
- **Database**: PostgreSQL / SQLite schema.
- **DevOps**: Docker, Docker Compose.

---

## 5. Local Installation & Setup

### Prerequisites
- Python 3.10+
- Node.js 18+

### Step 1: Clone & Configure
```bash
git clone https://github.com/example/monopoly-economic-sim.git
cd monopoly-economic-sim
cp .env.example .env
```

### Step 2: Backend Setup
```bash
cd backend
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
python main.py
```
The FastAPI backend server will launch at `http://localhost:8000`.

### Step 3: Frontend Setup
```bash
cd ../frontend
npm install
npm run dev
```
The React frontend application will launch at `http://localhost:3000`.

---

## 6. Running Tests

Run the backend test suite:
```bash
cd backend
pytest
```

---

## 7. Docker Deployment

Launch full-stack application with Docker Compose:
```bash
docker-compose up --build
```

- **Frontend**: `http://localhost:3000`
- **Backend API Docs**: `http://localhost:8000/docs`
- **PostgreSQL**: `localhost:5432`

---

## 8. License

MIT License
