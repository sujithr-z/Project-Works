import pytest
from app.game.game_engine import GameEngine
from app.banking.bank import BankingEngine
from app.market.stock_market import StockMarketEngine
from app.accounting.ledger import AccountingEngine

def test_game_creation_and_start():
    game = GameEngine.create_game(max_rounds=20)
    assert game.status == 'WAITING'
    
    ok1, _, p1 = GameEngine.add_player(game, "Alice")
    assert ok1 is True
    assert p1.cash == 1500.0

    ok2, _, p2 = GameEngine.add_player(game, "Bot Agent", is_ai=True)
    assert ok2 is True

    ok_start, msg = GameEngine.start_game(game)
    assert ok_start is True
    assert game.status == 'IN_PROGRESS'
    assert game.current_turn_index == 0

def test_property_purchase_and_development():
    game = GameEngine.create_game()
    _, _, p1 = GameEngine.add_player(game, "Bob")
    _, _, p2 = GameEngine.add_player(game, "Charlie")
    GameEngine.start_game(game)

    prop = game.properties[1] # Mediterranean Ave ($60)
    ok_buy, msg_buy = GameEngine.buy_property(game, p1.id, prop.id)
    assert ok_buy is True
    assert prop.owner_id == p1.id
    assert p1.cash == 1500.0 - prop.current_market_value

    # Upgrade property
    ok_dev, msg_dev = GameEngine.develop_property(game, p1.id, prop.id)
    assert ok_dev is True
    assert prop.development_level == 1
    assert p1.net_worth > 0

def test_loan_ltv_limit():
    game = GameEngine.create_game()
    _, _, p1 = GameEngine.add_player(game, "David")
    GameEngine.start_game(game)

    # Without properties, max loan should be 0
    max_loan = BankingEngine.calculate_max_loan(p1, game.properties)
    assert max_loan == 0.0

    # Buy property worth $300
    prop = game.properties[31] # Pacific Ave ($300)
    GameEngine.buy_property(game, p1.id, prop.id)

    max_loan_with_prop = BankingEngine.calculate_max_loan(p1, game.properties)
    assert max_loan_with_prop > 0.0 # 70% of market value

def test_stock_market_transaction():
    game = GameEngine.create_game()
    _, _, p1 = GameEngine.add_player(game, "Eve")
    GameEngine.start_game(game)

    stock = game.stocks[0] # BNK
    ok_buy, _ = StockMarketEngine.buy_stock(p1, stock, 5)
    assert ok_buy is True
    assert p1.stocks_owned[stock.symbol] == 5

    ok_sell, _ = StockMarketEngine.sell_stock(p1, stock, 2)
    assert ok_sell is True
    assert p1.stocks_owned[stock.symbol] == 3
