from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Dict, List
import json
from app.game.game_engine import GameEngine, GAMES_STORE

router = APIRouter(prefix="/ws", tags=["websocket"])

class ConnectionManager:
    def __init__(self):
        # game_id -> List[WebSocket]
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, game_id: str, websocket: WebSocket):
        await websocket.accept()
        if game_id not in self.active_connections:
            self.active_connections[game_id] = []
        self.active_connections[game_id].append(websocket)

    def disconnect(self, game_id: str, websocket: WebSocket):
        if game_id in self.active_connections:
            self.active_connections[game_id] = [ws for ws in self.active_connections[game_id] if ws != websocket]

    async def broadcast(self, game_id: str, message: dict):
        if game_id in self.active_connections:
            disconnected = []
            for ws in self.active_connections[game_id]:
                try:
                    await ws.send_json(message)
                except Exception:
                    disconnected.append(ws)
            for ws in disconnected:
                self.disconnect(game_id, ws)

manager = ConnectionManager()

@router.websocket("/games/{game_id}/{player_id}")
async def websocket_endpoint(websocket: WebSocket, game_id: str, player_id: str):
    await manager.connect(game_id, websocket)
    game = GameEngine.get_game(game_id)
    if game:
        await websocket.send_json({"type": "GAME_STATE", "data": game.dict()})
    
    try:
        while True:
            data = await websocket.receive_text()
            payload = json.loads(data)
            # When socket receives an action request, broadcast the latest game state
            current_game = GameEngine.get_game(game_id)
            if current_game:
                await manager.broadcast(game_id, {"type": "GAME_STATE", "data": current_game.dict()})
    except WebSocketDisconnect:
        manager.disconnect(game_id, websocket)
