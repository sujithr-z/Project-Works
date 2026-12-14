# Monopoly Economic Simulation - REST & WebSocket API Documentation

## Base REST URL
`http://localhost:8000/api`

## WebSocket URL
`ws://localhost:8000/ws/games/{game_id}/{player_id}`

---

## Endpoints

### 1. Create Game Room
- **POST** `/games`
- **Request Body**:
```json
{
  "max_rounds": 30
}
```
- **Response**: `{"game_id": "abc12345", "status": "WAITING", "message": "Game room created."}`

### 2. Join Game
- **POST** `/games/{game_id}/join`
- **Request Body**:
```json
{
  "username": "Alice"
}
```

### 3. Add AI Bot Player
- **POST** `/games/{game_id}/add-bot`
- **Request Body**:
```json
{
  "bot_name": "Economic AI"
}
```

### 4. Start Game
- **POST** `/games/{game_id}/start`

### 5. Execute Turn Action
- **POST** `/games/{game_id}/action`
- **Request Body**:
```json
{
  "player_id": "p_123456",
  "action_type": "roll_dice",
  "payload": {}
}
```
Supported `action_type` values:
- `roll_dice`
- `end_turn`
- `buy_property` (`payload`: `{"property_id": 1}`)
- `develop_property` (`payload`: `{"property_id": 1}`)
- `mortgage` (`payload`: `{"property_id": 1}`)
- `unmortgage` (`payload`: `{"property_id": 1}`)
- `request_loan` (`payload`: `{"amount": 500}`)
- `repay_loan` (`payload`: `{"loan_id": "xyz", "amount": 500}`)
- `buy_stock` (`payload`: `{"symbol": "BNK", "quantity": 5}`)
- `sell_stock` (`payload`: `{"symbol": "BNK", "quantity": 2}`)
- `buy_bond` (`payload`: `{"symbol": "GOV10Y", "quantity": 1}`)
- `sell_bond` (`payload`: `{"symbol": "GOV10Y", "quantity": 1}`)
