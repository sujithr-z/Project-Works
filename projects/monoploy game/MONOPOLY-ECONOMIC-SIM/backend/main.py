from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.games import router as games_router
from app.websocket.game_socket import router as ws_router

app = FastAPI(
    title="Monopoly Economic Simulation API",
    description="Server-authoritative backend engine for multiplayer monopoly economic game.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(games_router)
app.include_router(ws_router)

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "Monopoly Economic Simulation Backend"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
