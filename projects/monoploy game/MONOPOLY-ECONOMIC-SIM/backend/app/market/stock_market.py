import random
from typing import List, Tuple
from app.schemas import StockState, PlayerState, EconomicState

class StockMarketEngine:
    @staticmethod
    def get_initial_stocks() -> List[StockState]:
        stocks_data = [
            ('BNK', 'Global Zenith Bank', 'BANKING', 50.0, 0.04, 0.08),
            ('NRG', 'Apex Energy Group', 'ENERGY', 75.0, 0.03, 0.12),
            ('TECH', 'QuantumByte Systems', 'TECHNOLOGY', 120.0, 0.01, 0.18),
            ('IND', 'Titan Heavy Corp', 'INDUSTRIAL', 60.0, 0.035, 0.10),
            ('CNS', 'Omni Consumer Goods', 'CONSUMER', 40.0, 0.05, 0.06),
            ('RE', 'Metro Real Estate REIT', 'REAL_ESTATE', 85.0, 0.06, 0.14)
        ]
        res = []
        for sym, name, sec, price, div, vol in stocks_data:
            res.append(StockState(
                symbol=sym,
                name=name,
                sector=sec,
                price=price,
                previous_price=price,
                dividend_yield=div,
                volatility=vol,
                price_history=[price]
            ))
        return res

    @staticmethod
    def update_stock_prices(stocks: List[StockState], economy: EconomicState) -> None:
        regime_drift = {
            'RECOVERY': 0.02,
            'EXPANSION': 0.05,
            'BOOM': 0.09,
            'INFLATION': -0.01,
            'TIGHTENING': -0.04,
            'RECESSION': -0.08
        }
        base_drift = regime_drift.get(economy.regime, 0.01)

        for s in stocks:
            s.previous_price = s.price
            noise = random.gauss(0, s.volatility)
            
            # Sector-specific adjustments based on interest rates / regime
            sector_mod = 0.0
            if s.sector == 'BANKING' and economy.central_bank_rate > 0.06:
                sector_mod = 0.03 # Banks gain from higher margins
            elif s.sector == 'REAL_ESTATE' and economy.central_bank_rate > 0.06:
                sector_mod = -0.05 # Real estate suffers under high rates
            elif s.sector == 'TECHNOLOGY' and economy.regime in ['BOOM', 'EXPANSION']:
                sector_mod = 0.04

            change_pct = base_drift + sector_mod + noise
            new_price = s.price * (1.0 + change_pct)
            s.price = round(max(2.0, new_price), 2)
            s.price_history.append(s.price)
            if len(s.price_history) > 20:
                s.price_history.pop(0)

    @staticmethod
    def buy_stock(player: PlayerState, stock: StockState, quantity: int) -> Tuple[bool, str]:
        if quantity <= 0:
            return False, 'Quantity must be greater than zero.'
        cost = stock.price * quantity
        if player.cash < cost:
            return False, f'Insufficient cash () to buy {quantity} shares of {stock.symbol} ().'
        
        player.cash -= cost
        player.stocks_owned[stock.symbol] = player.stocks_owned.get(stock.symbol, 0) + quantity
        return True, f'Bought {quantity} shares of {stock.symbol} @  each.'

    @staticmethod
    def sell_stock(player: PlayerState, stock: StockState, quantity: int) -> Tuple[bool, str]:
        if quantity <= 0:
            return False, 'Quantity must be greater than zero.'
        current_qty = player.stocks_owned.get(stock.symbol, 0)
        if current_qty < quantity:
            return False, f'You only own {current_qty} shares of {stock.symbol}.'

        revenue = stock.price * quantity
        player.cash += revenue
        player.stocks_owned[stock.symbol] = current_qty - quantity
        if player.stocks_owned[stock.symbol] == 0:
            del player.stocks_owned[stock.symbol]
        return True, f'Sold {quantity} shares of {stock.symbol} @  each for .'
