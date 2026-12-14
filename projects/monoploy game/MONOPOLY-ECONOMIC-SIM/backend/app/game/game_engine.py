import random
import uuid
from typing import Dict, List, Optional, Tuple, Any
from app.schemas import GameState, PlayerState, PropertyState, StockState, BondState, TradeOfferSchema
from app.accounting.ledger import AccountingEngine
from app.property.property_market import PropertyMarketEngine
from app.banking.bank import BankingEngine
from app.market.stock_market import StockMarketEngine
from app.market.bond_market import BondMarketEngine
from app.economy.economic_engine import EconomicEngine
from app.events.event_engine import EventEngine

# Global in-memory storage of active games
GAMES_STORE: Dict[str, GameState] = {}

class GameEngine:
    @staticmethod
    def create_game(max_rounds: int = 30) -> GameState:
        game_id = str(uuid.uuid4())[:8]
        game = GameState(
            game_id=game_id,
            status='WAITING',
            max_rounds=max_rounds,
            properties=PropertyMarketEngine.get_initial_properties(),
            stocks=StockMarketEngine.get_initial_stocks(),
            bonds=BondMarketEngine.get_initial_bonds()
        )
        GAMES_STORE[game_id] = game
        return game

    @staticmethod
    def get_game(game_id: str) -> Optional[GameState]:
        return GAMES_STORE.get(game_id)

    @staticmethod
    def add_player(game: GameState, username: str, is_ai: bool = False) -> Tuple[bool, str, Optional[PlayerState]]:
        if game.status != 'WAITING':
            return False, 'Cannot join game in progress.', None
        if len(game.players) >= 6:
            return False, 'Game lobby is full (max 6 players).', None
        
        player_id = f"p_{str(uuid.uuid4())[:6]}"
        player = PlayerState(
            id=player_id,
            username=username,
            is_ai=is_ai,
            cash=1500.0,
            position=0
        )
        # Recalculate initial net worth
        AccountingEngine.recalculate_player(player, game.properties, game.stocks, game.bonds)
        game.players.append(player)
        
        # Log entry
        entry = AccountingEngine.create_entry(game.game_id, player.id, 'JOIN_GAME', 1500.0, f'{username} joined game with $1,500.')
        game.ledger.append(entry)

        return True, f'Player {username} joined!', player

    @staticmethod
    def start_game(game: GameState) -> Tuple[bool, str]:
        if len(game.players) < 2:
            return False, 'At least 2 players are required to start.'
        game.status = 'IN_PROGRESS'
        game.current_turn_index = 0
        game.current_round = 1
        game.last_action_message = f'Game Started! Round 1. It is {game.players[0].username}\'s turn.'
        return True, game.last_action_message

    @staticmethod
    def roll_dice(game: GameState, player_id: str) -> Tuple[bool, str]:
        if game.status != 'IN_PROGRESS':
            return False, 'Game is not in progress.'
        
        curr_player = game.players[game.current_turn_index]
        if curr_player.id != player_id:
            return False, 'It is not your turn.'

        d1 = random.randint(1, 6)
        d2 = random.randint(1, 6)
        total_steps = d1 + d2
        game.dice_roll = [d1, d2]

        old_pos = curr_player.position
        new_pos = (old_pos + total_steps) % 40
        curr_player.position = new_pos

        msg = f'{curr_player.username} rolled [{d1}, {d2}] and moved to tile {new_pos}.'

        # Check passing GO
        if new_pos < old_pos: # Wrapped around board
            salary = 200.0 * (1.0 + game.economy.inflation_rate)
            curr_player.cash += salary
            msg += f' Passed GO! Collected ${salary:.2f} salary.'
            entry = AccountingEngine.create_entry(game.game_id, curr_player.id, 'GO_SALARY', salary, 'Passed GO salary collected.')
            game.ledger.append(entry)

        # Handle tile landing effect
        tile = game.properties[new_pos]
        tile_msg = GameEngine._handle_tile_landing(game, curr_player, tile)
        full_msg = f'{msg} {tile_msg}'
        game.last_action_message = full_msg

        # Update recalculations
        AccountingEngine.recalculate_player(curr_player, game.properties, game.stocks, game.bonds)

        # Auto trigger AI if player is AI
        if curr_player.is_ai and curr_player.status == 'ACTIVE':
            GameEngine._process_ai_decisions(game, curr_player)

        return True, full_msg

    @staticmethod
    def _handle_tile_landing(game: GameState, player: PlayerState, tile: PropertyState) -> str:
        if tile.tile_type in ['PROPERTY', 'RAILROAD', 'UTILITY']:
            if tile.owner_id is None:
                return f'Landed on unowned {tile.name}. Price: ${tile.current_market_value:.2f}.'
            elif tile.owner_id != player.id and not tile.is_mortgaged:
                # Pay rent
                rent = tile.current_rent
                owner = next((p for p in game.players if p.id == tile.owner_id), None)
                if owner and owner.status == 'ACTIVE':
                    pay_amt = min(player.cash, rent)
                    player.cash -= pay_amt
                    owner.cash += pay_amt
                    entry = AccountingEngine.create_entry(game.game_id, player.id, 'RENT_PAYMENT', pay_amt, f'Paid rent for {tile.name} to {owner.username}.')
                    game.ledger.append(entry)
                    if player.cash < 0:
                        player.status = 'LIQUIDITY_CRISIS'
                    return f'Landed on {tile.name} owned by {owner.username}. Paid ${pay_amt:.2f} rent.'
            elif tile.owner_id == player.id:
                return f'Landed on your property {tile.name}.'

        elif tile.tile_type == 'TAX':
            tax_amt = 150.0 * (1.0 + game.economy.inflation_rate)
            player.cash -= tax_amt
            entry = AccountingEngine.create_entry(game.game_id, player.id, 'TAX_PAYMENT', tax_amt, f'Paid tax at {tile.name}.')
            game.ledger.append(entry)
            if player.cash < 0:
                player.status = 'LIQUIDITY_CRISIS'
            return f'Landed on {tile.name}. Paid ${tax_amt:.2f} in economic taxes.'

        elif tile.tile_type == 'CHANCE':
            evt, evt_msg = EventEngine.trigger_random_event(game)
            entry = AccountingEngine.create_entry(game.game_id, player.id, 'ECONOMIC_EVENT', 0.0, evt_msg)
            game.ledger.append(entry)
            return evt_msg

        return f'Landed on {tile.name}.'

    @staticmethod
    def buy_property(game: GameState, player_id: str, property_id: int) -> Tuple[bool, str]:
        player = next((p for p in game.players if p.id == player_id), None)
        if not player or player.status != 'ACTIVE':
            return False, 'Player invalid or inactive.'

        prop = next((pr for pr in game.properties if pr.id == property_id), None)
        if not prop:
            return False, 'Property not found.'
        if prop.owner_id is not None:
            return False, 'Property is already owned.'

        price = prop.current_market_value
        if player.cash < price:
            return False, f'Insufficient cash (${player.cash:.2f}) to purchase {prop.name} (${price:.2f}).'

        player.cash -= price
        prop.owner_id = player.id
        if prop.id not in player.properties_owned:
            player.properties_owned.append(prop.id)

        entry = AccountingEngine.create_entry(game.game_id, player.id, 'PROPERTY_PURCHASE', price, f'Purchased {prop.name} for ${price:.2f}.')
        game.ledger.append(entry)
        AccountingEngine.recalculate_player(player, game.properties, game.stocks, game.bonds)
        return True, f'Purchased {prop.name} for ${price:.2f}.'

    @staticmethod
    def develop_property(game: GameState, player_id: str, property_id: int) -> Tuple[bool, str]:
        player = next((p for p in game.players if p.id == player_id), None)
        if not player or player.status != 'ACTIVE':
            return False, 'Player invalid or inactive.'

        prop = next((pr for pr in game.properties if pr.id == property_id), None)
        if not prop or prop.owner_id != player.id:
            return False, 'You do not own this property.'
        if prop.development_level >= 3:
            return False, 'Property is already fully developed (High-Value).'

        cost = prop.base_price * 0.50 * (1.0 + game.economy.inflation_rate)
        if player.cash < cost:
            return False, f'Insufficient cash (${player.cash:.2f}) for development (${cost:.2f} required).'

        player.cash -= cost
        prop.development_level += 1
        PropertyMarketEngine.update_market_values(game.properties, game.economy)

        entry = AccountingEngine.create_entry(game.game_id, player.id, 'PROPERTY_DEVELOPMENT', cost, f'Upgraded {prop.name} to Level {prop.development_level}.')
        game.ledger.append(entry)
        AccountingEngine.recalculate_player(player, game.properties, game.stocks, game.bonds)
        return True, f'Upgraded {prop.name} to development level {prop.development_level}.'

    @staticmethod
    def end_turn(game: GameState, player_id: str) -> Tuple[bool, str]:
        if game.status != 'IN_PROGRESS':
            return False, 'Game is not in progress.'

        curr_player = game.players[game.current_turn_index]
        if curr_player.id != player_id:
            return False, 'Not your turn.'

        # Advance turn index to next active player
        active_players = [p for p in game.players if p.status in ['ACTIVE', 'LIQUIDITY_CRISIS']]
        if len(active_players) <= 1:
            game.status = 'GAME_OVER'
            return True, 'Game Over! Only one player remains active.'

        next_idx = (game.current_turn_index + 1) % len(game.players)
        while game.players[next_idx].status not in ['ACTIVE', 'LIQUIDITY_CRISIS']:
            next_idx = (next_idx + 1) % len(game.players)

        # If wrapped to turn index 0, advance round
        if next_idx <= game.current_turn_index:
            game.current_round += 1
            # Step economic engine
            eco_shifted, eco_msg = EconomicEngine.step_economic_cycle(game.economy)
            # Update stock & bond & property market prices
            StockMarketEngine.update_stock_prices(game.stocks, game.economy)
            BondMarketEngine.update_bond_prices(game.bonds, game.economy)
            PropertyMarketEngine.update_market_values(game.properties, game.economy)

        game.current_turn_index = next_idx
        next_player = game.players[next_idx]
        
        # Recalculate all players
        for p in game.players:
            AccountingEngine.recalculate_player(p, game.properties, game.stocks, game.bonds)

        if game.current_round > game.max_rounds:
            game.status = 'GAME_OVER'
            game.last_action_message = 'Max rounds reached! Game completed. Winner determined by highest net worth.'
            return True, game.last_action_message

        game.last_action_message = f'Turn ended. It is now {next_player.username}\'s turn (Round {game.current_round}).'

        # Auto-trigger AI if next player is AI
        if next_player.is_ai and next_player.status == 'ACTIVE':
            GameEngine.roll_dice(game, next_player.id)

        return True, game.last_action_message

    @staticmethod
    def _process_ai_decisions(game: GameState, ai_player: PlayerState):
        # AI Property purchase decision
        tile = game.properties[ai_player.position]
        if tile.tile_type in ['PROPERTY', 'RAILROAD', 'UTILITY'] and tile.owner_id is None:
            if ai_player.cash >= tile.current_market_value + 200:
                GameEngine.buy_property(game, ai_player.id, tile.id)

        # AI Stock buying decision if cash > $600
        if ai_player.cash > 600:
            cheap_stock = min(game.stocks, key=lambda s: s.price)
            StockMarketEngine.buy_stock(ai_player, cheap_stock, 2)

        # AI Development decision
        for pid in ai_player.properties_owned:
            prop = next((p for p in game.properties if p.id == pid), None)
            if prop and prop.development_level < 2 and ai_player.cash > 500:
                GameEngine.develop_property(game, ai_player.id, prop.id)
                break
