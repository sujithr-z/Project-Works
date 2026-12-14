from typing import List, Tuple
from app.schemas import BondState, PlayerState, EconomicState

class BondMarketEngine:
    @staticmethod
    def get_initial_bonds() -> List[BondState]:
        return [
            BondState(
                symbol='GOV10Y',
                name='10-Year Government Treasury',
                issuer='Central Treasury',
                face_value=100.0,
                coupon_rate=0.045,
                maturity_years=10,
                current_price=100.0
            ),
            BondState(
                symbol='CORPAA',
                name='AA Corporate Infrastructure Bond',
                issuer='Global Infra Inc.',
                face_value=100.0,
                coupon_rate=0.07,
                maturity_years=5,
                current_price=100.0
            )
        ]

    @staticmethod
    def update_bond_prices(bonds: List[BondState], economy: EconomicState) -> None:
        for b in bonds:
            # Bond Price formula inversely proportional to central bank interest rate
            discount_factor = (1.0 + economy.central_bank_rate) ** 2
            new_price = (b.face_value * (1 + b.coupon_rate)) / discount_factor
            b.current_price = round(max(30.0, min(180.0, new_price)), 2)

    @staticmethod
    def buy_bond(player: PlayerState, bond: BondState, quantity: int) -> Tuple[bool, str]:
        if quantity <= 0:
            return False, 'Quantity must be positive.'
        cost = bond.current_price * quantity
        if player.cash < cost:
            return False, f'Insufficient cash () to buy {quantity} bonds ().'
        
        player.cash -= cost
        player.bonds_owned[bond.symbol] = player.bonds_owned.get(bond.symbol, 0) + quantity
        return True, f'Bought {quantity} units of {bond.symbol} @ .'

    @staticmethod
    def sell_bond(player: PlayerState, bond: BondState, quantity: int) -> Tuple[bool, str]:
        if quantity <= 0:
            return False, 'Quantity must be positive.'
        owned = player.bonds_owned.get(bond.symbol, 0)
        if owned < quantity:
            return False, f'You only own {owned} units of {bond.symbol}.'

        revenue = bond.current_price * quantity
        player.cash += revenue
        player.bonds_owned[bond.symbol] = owned - quantity
        if player.bonds_owned[bond.symbol] == 0:
            del player.bonds_owned[bond.symbol]
        return True, f'Sold {quantity} units of {bond.symbol} for .'
