import uuid
from datetime import datetime
from typing import List
from app.schemas import LedgerEntrySchema, PlayerState, PropertyState, StockState, BondState

class AccountingEngine:
    @staticmethod
    def create_entry(game_id: str, player_id: str, transaction_type: str, amount: float, description: str) -> LedgerEntrySchema:
        return LedgerEntrySchema(
            id=str(uuid.uuid4())[:8],
            game_id=game_id,
            player_id=player_id,
            transaction_type=transaction_type,
            amount=round(amount, 2),
            description=description,
            timestamp=datetime.utcnow().strftime('%H:%M:%S')
        )

    @staticmethod
    def recalculate_player(player: PlayerState, properties: List[PropertyState], stocks: List[StockState], bonds: List[BondState]) -> None:
        # Calculate Property Assets
        prop_asset = 0.0
        prop_dict = {p.id: p for p in properties}
        for pid in player.properties_owned:
            if pid in prop_dict:
                p = prop_dict[pid]
                if not p.is_mortgaged:
                    prop_asset += p.current_market_value
                else:
                    prop_asset += p.current_market_value * 0.5 # Mortgaged valuation

        # Calculate Stock Assets
        stock_asset = 0.0
        stock_dict = {s.symbol: s for s in stocks}
        for sym, qty in player.stocks_owned.items():
            if sym in stock_dict:
                stock_asset += stock_dict[sym].price * qty

        # Calculate Bond Assets
        bond_asset = 0.0
        bond_dict = {b.symbol: b for b in bonds}
        for sym, qty in player.bonds_owned.items():
            if sym in bond_dict:
                bond_asset += bond_dict[sym].current_price * qty

        total_assets = player.cash + prop_asset + stock_asset + bond_asset

        # Liabilities
        total_liabilities = 0.0
        for loan in player.loans:
            total_liabilities += loan.get('remaining_balance', 0.0)

        # Mortgages debt obligations
        for pid in player.mortgages:
            if pid in prop_dict:
                total_liabilities += prop_dict[pid].base_price * 0.5

        net_worth = total_assets - total_liabilities

        # Cash flow estimate: Income - Debt service
        rental_income = sum(prop_dict[pid].current_rent for pid in player.properties_owned if pid in prop_dict and not prop_dict[pid].is_mortgaged)
        debt_service = sum(loan.get('payment_per_round', 0.0) for loan in player.loans)
        cash_flow = rental_income - debt_service

        player.total_assets = round(total_assets, 2)
        player.total_liabilities = round(total_liabilities, 2)
        player.net_worth = round(net_worth, 2)
        player.cash_flow = round(cash_flow, 2)
