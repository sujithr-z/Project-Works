from app.schemas import EconomicState
from typing import Tuple

REGIMES = ['RECOVERY', 'EXPANSION', 'BOOM', 'INFLATION', 'TIGHTENING', 'RECESSION']

class EconomicEngine:
    @staticmethod
    def step_economic_cycle(economy: EconomicState) -> Tuple[bool, str]:
        economy.cycle_round += 1
        message = ''
        
        if economy.cycle_round % 4 == 0:
            current_idx = REGIMES.index(economy.regime)
            next_idx = (current_idx + 1) % len(REGIMES)
            old_regime = economy.regime
            economy.regime = REGIMES[next_idx]
            message = f'Economic Regime shifted from {old_regime} to {economy.regime}!'
            
            if economy.regime == 'RECOVERY':
                economy.central_bank_rate = 0.03
                economy.inflation_rate = 0.015
            elif economy.regime == 'EXPANSION':
                economy.central_bank_rate = 0.05
                economy.inflation_rate = 0.025
            elif economy.regime == 'BOOM':
                economy.central_bank_rate = 0.08
                economy.inflation_rate = 0.04
            elif economy.regime == 'INFLATION':
                economy.central_bank_rate = 0.12
                economy.inflation_rate = 0.07
            elif economy.regime == 'TIGHTENING':
                economy.central_bank_rate = 0.15
                economy.inflation_rate = 0.04
            elif economy.regime == 'RECESSION':
                economy.central_bank_rate = 0.02
                economy.inflation_rate = 0.01
                
        economy.active_events = [e for e in economy.active_events if e.get('remaining_rounds', 1) > 1]
        for e in economy.active_events:
            e['remaining_rounds'] = e.get('remaining_rounds', 1) - 1

        return (len(message) > 0), message
