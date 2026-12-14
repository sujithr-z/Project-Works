import random
from typing import Dict, Any, Tuple
from app.schemas import EconomicState, GameState

EVENTS_DB = [
    {
        'id': 'RATE_HIKE',
        'name': 'Central Bank Rate Hike',
        'description': 'Central Bank increases interest rates by 2.5% to curb inflation.',
        'duration': 3,
        'rate_change': 0.025,
        'stock_impact': -0.05
    },
    {
        'id': 'HOUSING_BOOM',
        'name': 'Real Estate Housing Boom',
        'description': 'Surge in housing demand drives property values up by 20%.',
        'duration': 3,
        'property_demand': 0.20
    },
    {
        'id': 'MARKET_CRASH',
        'name': 'Stock Market Flash Crash',
        'description': 'Panic selling drops stock market prices across all sectors.',
        'duration': 2,
        'stock_impact': -0.20
    },
    {
        'id': 'GOVERNMENT_STIMULUS',
        'name': 'Federal Stimulus Package',
        'description': 'All active players receive a $150 stimulus check!',
        'duration': 1,
        'stimulus_cash': 150.0
    },
    {
        'id': 'INFLATION_SHOCK',
        'name': 'Supply Chain Inflation Shock',
        'description': 'Inflation spikes by 3%, increasing property development costs & rent.',
        'duration': 2,
        'inflation_change': 0.03
    },
    {
        'id': 'BANK_RUN',
        'name': 'Liquidity & Banking Crisis',
        'description': 'Commercial bank tightens credit limits and increases loan rates.',
        'duration': 2,
        'rate_change': 0.03
    }
]

class EventEngine:
    @staticmethod
    def trigger_random_event(game: GameState) -> Tuple[Dict[str, Any], str]:
        event = random.choice(EVENTS_DB)
        event_copy = dict(event)
        event_copy['remaining_rounds'] = event['duration']
        game.economy.active_events.append(event_copy)

        if 'rate_change' in event:
            game.economy.central_bank_rate = min(0.20, game.economy.central_bank_rate + event['rate_change'])
        if 'inflation_change' in event:
            game.economy.inflation_rate = min(0.15, game.economy.inflation_rate + event['inflation_change'])
        if 'stimulus_cash' in event:
            for p in game.players:
                if p.status == 'ACTIVE':
                    p.cash += event['stimulus_cash']
        if 'stock_impact' in event:
            for s in game.stocks:
                s.price = round(max(2.0, s.price * (1.0 + event['stock_impact'])), 2)

        return event, f'ECONOMIC EVENT: {event["name"]} - {event["description"]}'
