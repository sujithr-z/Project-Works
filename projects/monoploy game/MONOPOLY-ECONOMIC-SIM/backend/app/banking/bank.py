import uuid
from typing import List, Tuple, Dict, Any
from app.schemas import PlayerState, PropertyState, EconomicState

class BankingEngine:
    @staticmethod
    def calculate_max_loan(player: PlayerState, properties: List[PropertyState]) -> float:
        # Sum current market values of unmortgaged properties
        prop_dict = {p.id: p for p in properties}
        total_collateral_val = 0.0
        for pid in player.properties_owned:
            if pid in prop_dict and not prop_dict[pid].is_mortgaged:
                total_collateral_val += prop_dict[pid].current_market_value

        allowed_loan = total_collateral_val * 0.70
        existing_loans = sum(l.get('remaining_balance', 0.0) for l in player.loans)
        available = max(0.0, allowed_loan - existing_loans)
        return round(available, 2)

    @staticmethod
    def calculate_interest_rate(player: PlayerState, economy: EconomicState) -> float:
        d_to_a = player.total_liabilities / max(1.0, player.total_assets)
        risk_premium = min(0.12, d_to_a * 0.10)
        rate = economy.central_bank_rate + risk_premium
        return round(max(0.01, min(0.25, rate)), 4)

    @staticmethod
    def issue_loan(player: PlayerState, properties: List[PropertyState], economy: EconomicState, amount: float) -> Tuple[bool, str]:
        max_allowed = BankingEngine.calculate_max_loan(player, properties)
        if amount <= 0:
            return False, 'Loan amount must be greater than zero.'
        if amount > max_allowed:
            return False, f'Loan denied. Max allowed loan based on 70% LTV is .'

        rate = BankingEngine.calculate_interest_rate(player, economy)
        payment_per_round = round(amount * (rate / 5 + 0.10), 2)

        loan_record = {
            'id': str(uuid.uuid4())[:8],
            'principal': amount,
            'interest_rate': rate,
            'remaining_balance': amount,
            'payment_per_round': payment_per_round,
            'term_rounds': 5,
            'status': 'ACTIVE'
        }
        player.loans.append(loan_record)
        player.cash += amount
        return True, f'Loan of  approved at {rate*100:.1f}% interest.'

    @staticmethod
    def repay_loan(player: PlayerState, loan_id: str, amount: float) -> Tuple[bool, str]:
        for loan in player.loans:
            if loan['id'] == loan_id and loan['status'] == 'ACTIVE':
                rem = loan['remaining_balance']
                pay_amt = min(amount, rem)
                if player.cash < pay_amt:
                    return False, f'Insufficient cash to pay .'
                player.cash -= pay_amt
                loan['remaining_balance'] = round(rem - pay_amt, 2)
                if loan['remaining_balance'] <= 0.01:
                    loan['status'] = 'PAID'
                    player.loans = [l for l in player.loans if l['id'] != loan_id]
                    return True, 'Loan paid in full!'
                return True, f'Paid  towards loan {loan_id}.'
        return False, 'Loan not found or inactive.'

    @staticmethod
    def mortgage_property(player: PlayerState, prop: PropertyState) -> Tuple[bool, str]:
        if prop.owner_id != player.id:
            return False, 'You do not own this property.'
        if prop.is_mortgaged:
            return False, 'Property is already mortgaged.'
        
        payout = round(prop.base_price * 0.50, 2)
        prop.is_mortgaged = True
        player.cash += payout
        if prop.id not in player.mortgages:
            player.mortgages.append(prop.id)
        return True, f'Mortgaged {prop.name} for .'

    @staticmethod
    def unmortgage_property(player: PlayerState, prop: PropertyState) -> Tuple[bool, str]:
        if prop.owner_id != player.id:
            return False, 'You do not own this property.'
        if not prop.is_mortgaged:
            return False, 'Property is not mortgaged.'

        cost = round(prop.base_price * 0.55, 2) # 50% principal + 10% interest
        if player.cash < cost:
            return False, f'Insufficient cash () to unmortgage {prop.name} ( required).'

        player.cash -= cost
        prop.is_mortgaged = False
        player.mortgages = [m for m in player.mortgages if m != prop.id]
        return True, f'Unmortgaged {prop.name} for .'
