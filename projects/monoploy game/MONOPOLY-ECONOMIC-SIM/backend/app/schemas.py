from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any

class PlayerState(BaseModel):
    id: str
    username: str
    is_ai: bool = False
    cash: float
    position: int = 0
    status: str = 'ACTIVE' # ACTIVE, LIQUIDITY_CRISIS, DEFAULT, BANKRUPT
    total_assets: float = 0.0
    total_liabilities: float = 0.0
    net_worth: float = 0.0
    cash_flow: float = 0.0
    credit_score: int = 700
    credit_limit: float = 1000.0
    properties_owned: List[int] = []
    stocks_owned: Dict[str, int] = {} # symbol -> quantity
    bonds_owned: Dict[str, int] = {} # symbol -> quantity
    loans: List[Dict[str, Any]] = []
    mortgages: List[int] = []
    insurance_policies: List[str] = []

class PropertyState(BaseModel):
    id: int
    name: str
    group: str
    tile_type: str # PROPERTY, RAILROAD, UTILITY, SPECIAL, TAX, CHANCE, BANK
    base_price: float
    current_market_value: float
    base_rent: float
    current_rent: float
    development_level: int = 0 # 0: Raw, 1: Developed, 2: Commercial, 3: High-Value
    owner_id: Optional[str] = None
    is_mortgaged: bool = False
    demand_index: float = 1.0
    supply_index: float = 1.0

class StockState(BaseModel):
    symbol: str
    name: str
    sector: str
    price: float
    previous_price: float
    dividend_yield: float
    volatility: float
    price_history: List[float] = []

class BondState(BaseModel):
    symbol: str
    name: str
    issuer: str
    face_value: float
    coupon_rate: float
    maturity_years: int
    current_price: float

class EconomicState(BaseModel):
    regime: str = 'EXPANSION' # RECOVERY, EXPANSION, BOOM, INFLATION, TIGHTENING, RECESSION
    cycle_round: int = 1
    central_bank_rate: float = 0.05
    inflation_rate: float = 0.025
    money_supply: float = 10000.0
    active_events: List[Dict[str, Any]] = []

class LedgerEntrySchema(BaseModel):
    id: str
    game_id: str
    player_id: str
    transaction_type: str
    amount: float
    description: str
    timestamp: str

class TradeOfferSchema(BaseModel):
    id: str
    sender_id: str
    receiver_id: str
    offer_cash: float = 0.0
    offer_properties: List[int] = []
    request_cash: float = 0.0
    request_properties: List[int] = []
    status: str = 'PENDING' # PENDING, ACCEPTED, REJECTED

class GameState(BaseModel):
    game_id: str
    status: str = 'WAITING' # WAITING, IN_PROGRESS, GAME_OVER
    current_turn_index: int = 0
    current_round: int = 1
    max_rounds: int = 30
    dice_roll: List[int] = [0, 0]
    last_action_message: str = 'Game created. Waiting for players.'
    players: List[PlayerState] = []
    properties: List[PropertyState] = []
    stocks: List[StockState] = []
    bonds: List[BondState] = []
    economy: EconomicState = EconomicState()
    trade_offers: List[TradeOfferSchema] = []
    ledger: List[LedgerEntrySchema] = []
