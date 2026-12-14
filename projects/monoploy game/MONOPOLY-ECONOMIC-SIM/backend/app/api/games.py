from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
from app.game.game_engine import GameEngine, GAMES_STORE
from app.banking.bank import BankingEngine
from app.market.stock_market import StockMarketEngine
from app.market.bond_market import BondMarketEngine
from app.accounting.ledger import AccountingEngine

router = APIRouter(prefix="/api/games", tags=["games"])

class CreateGameRequest(BaseModel):
    max_rounds: int = 30

class JoinGameRequest(BaseModel):
    username: str

class AddBotRequest(BaseModel):
    bot_name: str = "Economic AI"

class ActionRequest(BaseModel):
    player_id: str
    action_type: str # roll_dice, end_turn, buy_property, develop_property, mortgage, unmortgage, request_loan, repay_loan, buy_stock, sell_stock, buy_bond, sell_bond
    payload: Optional[Dict[str, Any]] = {}

@router.post("")
def create_game(req: CreateGameRequest):
    game = GameEngine.create_game(req.max_rounds)
    return {"game_id": game.game_id, "status": game.status, "message": "Game room created."}

@router.get("")
def list_games():
    res = []
    for gid, g in GAMES_STORE.items():
        res.append({
            "game_id": gid,
            "status": g.status,
            "players_count": len(g.players),
            "current_round": g.current_round
        })
    return res

@router.get("/{game_id}")
def get_game(game_id: str):
    game = GameEngine.get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found.")
    return game.dict()

@router.post("/{game_id}/join")
def join_game(game_id: str, req: JoinGameRequest):
    game = GameEngine.get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found.")
    ok, msg, player = GameEngine.add_player(game, req.username)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
    return {"message": msg, "player": player.dict(), "game_id": game_id}

@router.post("/{game_id}/add-bot")
def add_bot(game_id: str, req: AddBotRequest):
    game = GameEngine.get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found.")
    ok, msg, bot = GameEngine.add_player(game, req.bot_name, is_ai=True)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
    return {"message": msg, "bot": bot.dict()}

@router.post("/{game_id}/start")
def start_game(game_id: str):
    game = GameEngine.get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found.")
    ok, msg = GameEngine.start_game(game)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
    return {"message": msg, "game": game.dict()}

@router.post("/{game_id}/action")
def process_action(game_id: str, req: ActionRequest):
    game = GameEngine.get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found.")

    player = next((p for p in game.players if p.id == req.player_id), None)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found.")

    act = req.action_type
    payload = req.payload or {}
    ok, msg = False, "Unknown action."

    if act == "roll_dice":
        ok, msg = GameEngine.roll_dice(game, req.player_id)
    elif act == "end_turn":
        ok, msg = GameEngine.end_turn(game, req.player_id)
    elif act == "buy_property":
        pid = payload.get("property_id")
        ok, msg = GameEngine.buy_property(game, req.player_id, pid)
    elif act == "develop_property":
        pid = payload.get("property_id")
        ok, msg = GameEngine.develop_property(game, req.player_id, pid)
    elif act == "mortgage":
        pid = payload.get("property_id")
        prop = next((p for p in game.properties if p.id == pid), None)
        if prop:
            ok, msg = BankingEngine.mortgage_property(player, prop)
            AccountingEngine.recalculate_player(player, game.properties, game.stocks, game.bonds)
    elif act == "unmortgage":
        pid = payload.get("property_id")
        prop = next((p for p in game.properties if p.id == pid), None)
        if prop:
            ok, msg = BankingEngine.unmortgage_property(player, prop)
            AccountingEngine.recalculate_player(player, game.properties, game.stocks, game.bonds)
    elif act == "request_loan":
        amt = float(payload.get("amount", 0))
        ok, msg = BankingEngine.issue_loan(player, game.properties, game.economy, amt)
        AccountingEngine.recalculate_player(player, game.properties, game.stocks, game.bonds)
    elif act == "repay_loan":
        loan_id = payload.get("loan_id")
        amt = float(payload.get("amount", 0))
        ok, msg = BankingEngine.repay_loan(player, loan_id, amt)
        AccountingEngine.recalculate_player(player, game.properties, game.stocks, game.bonds)
    elif act == "buy_stock":
        sym = payload.get("symbol")
        qty = int(payload.get("quantity", 0))
        stk = next((s for s in game.stocks if s.symbol == sym), None)
        if stk:
            ok, msg = StockMarketEngine.buy_stock(player, stk, qty)
            AccountingEngine.recalculate_player(player, game.properties, game.stocks, game.bonds)
    elif act == "sell_stock":
        sym = payload.get("symbol")
        qty = int(payload.get("quantity", 0))
        stk = next((s for s in game.stocks if s.symbol == sym), None)
        if stk:
            ok, msg = StockMarketEngine.sell_stock(player, stk, qty)
            AccountingEngine.recalculate_player(player, game.properties, game.stocks, game.bonds)
    elif act == "buy_bond":
        sym = payload.get("symbol")
        qty = int(payload.get("quantity", 0))
        bnd = next((b for b in game.bonds if b.symbol == sym), None)
        if bnd:
            ok, msg = BondMarketEngine.buy_bond(player, bnd, qty)
            AccountingEngine.recalculate_player(player, game.properties, game.stocks, game.bonds)
    elif act == "sell_bond":
        sym = payload.get("symbol")
        qty = int(payload.get("quantity", 0))
        bnd = next((b for b in game.bonds if b.symbol == sym), None)
        if bnd:
            ok, msg = BondMarketEngine.sell_bond(player, bnd, qty)
            AccountingEngine.recalculate_player(player, game.properties, game.stocks, game.bonds)

    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    return {"message": msg, "game": game.dict()}
