-- MONOPOLY ECONOMIC SIMULATION DATABASE SCHEMA

CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(64) PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS games (
    id VARCHAR(64) PRIMARY KEY,
    status VARCHAR(30) DEFAULT 'WAITING',
    current_round INT DEFAULT 1,
    max_rounds INT DEFAULT 30,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS game_players (
    game_id VARCHAR(64) REFERENCES games(id),
    player_id VARCHAR(64) REFERENCES users(id),
    cash NUMERIC(12, 2) DEFAULT 1500.00,
    position INT DEFAULT 0,
    status VARCHAR(30) DEFAULT 'ACTIVE',
    net_worth NUMERIC(12, 2) DEFAULT 1500.00,
    PRIMARY KEY (game_id, player_id)
);

CREATE TABLE IF NOT EXISTS properties (
    id INT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    group_name VARCHAR(50) NOT NULL,
    base_price NUMERIC(10, 2) NOT NULL,
    base_rent NUMERIC(10, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS property_ownership (
    game_id VARCHAR(64) REFERENCES games(id),
    property_id INT REFERENCES properties(id),
    owner_id VARCHAR(64) REFERENCES users(id),
    development_level INT DEFAULT 0,
    is_mortgaged BOOLEAN DEFAULT FALSE,
    PRIMARY KEY (game_id, property_id)
);

CREATE TABLE IF NOT EXISTS stocks (
    symbol VARCHAR(10) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    sector VARCHAR(50) NOT NULL,
    base_price NUMERIC(10, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS stock_holdings (
    game_id VARCHAR(64) REFERENCES games(id),
    player_id VARCHAR(64) REFERENCES users(id),
    stock_symbol VARCHAR(10) REFERENCES stocks(symbol),
    quantity INT DEFAULT 0,
    PRIMARY KEY (game_id, player_id, stock_symbol)
);

CREATE TABLE IF NOT EXISTS ledger_entries (
    id VARCHAR(64) PRIMARY KEY,
    game_id VARCHAR(64) REFERENCES games(id),
    player_id VARCHAR(64) REFERENCES users(id),
    transaction_type VARCHAR(50) NOT NULL,
    amount NUMERIC(12, 2) NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
