const API_BASE = '/api';

export async function createGame(maxRounds = 30) {
  const res = await fetch(`${API_BASE}/games`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ max_rounds: maxRounds })
  });
  return res.json();
}

export async function listGames() {
  const res = await fetch(`${API_BASE}/games`);
  return res.json();
}

export async function getGame(gameId) {
  const res = await fetch(`${API_BASE}/games/${gameId}`);
  return res.json();
}

export async function joinGame(gameId, username) {
  const res = await fetch(`${API_BASE}/games/${gameId}/join`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username })
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || 'Failed to join game');
  }
  return res.json();
}

export async function addBot(gameId, botName = "Economic AI") {
  const res = await fetch(`${API_BASE}/games/${gameId}/add-bot`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ bot_name: botName })
  });
  return res.json();
}

export async function startGame(gameId) {
  const res = await fetch(`${API_BASE}/games/${gameId}/start`, {
    method: 'POST'
  });
  return res.json();
}

export async function sendAction(gameId, playerId, actionType, payload = {}) {
  const res = await fetch(`${API_BASE}/games/${gameId}/action`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      player_id: playerId,
      action_type: actionType,
      payload
    })
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || 'Action failed');
  }
  return res.json();
}
