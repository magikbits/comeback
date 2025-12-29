# Trade Monitoring and Dashboard System

## Overview

This trading bot now includes a comprehensive trade monitoring and dashboard system that records all executed trades to a SQLite database and provides a web-based interface for viewing and analyzing trading performance.

## Features

### 1. Trade Recording (`TradeRecorder`)
- **Automatic Recording**: Listens to `ORDER` events with `FILLED` status
- **P&L Calculation**: Tracks position cost basis and calculates profit/loss for each trade
- **Persistent Storage**: Saves all trade data to SQLite database
- **Non-Intrusive**: Operates independently without modifying core trading logic

### 2. Web Dashboard
- **Real-time Statistics**: Total trades, P&L, win rate, average P&L
- **Trade List**: Paginated view of all trades with filtering options
- **Filtering**: Filter by symbol, side (BUY/SELL), and date range
- **Auto-refresh**: Dashboard updates every 5 seconds
- **Responsive Design**: Clean, modern interface

### 3. Database (`persistence` module)
- **SQLite Backend**: Lightweight, file-based database
- **Indexed Queries**: Fast lookups by timestamp, symbol, and side
- **Trade Model**: Stores timestamp, symbol, side, quantity, price, total value, and P&L

## Architecture

```
bot/
├── persistence/          # Database layer
│   ├── database.py      # SQLite connection and queries
│   └── models.py        # Trade data model
├── monitoring/          # Trade recording
│   └── trade_recorder.py # Event listener for filled orders
└── dashboard/           # Web interface
    ├── api.py          # FastAPI endpoints
    ├── server.py       # Dashboard server wrapper
    └── static/
        └── index.html  # Frontend interface
```

## Configuration

Edit `main.py` to enable/disable monitoring:

```python
# Configuration
ENABLE_MONITORING = True  # Set to False to disable trade recording
ENABLE_DASHBOARD = True   # Set to False to disable web dashboard
DASHBOARD_HOST = "127.0.0.1"
DASHBOARD_PORT = 8000
```

## Usage

### Starting the Bot

```bash
cd bot
python main.py
```

The dashboard will be available at: **http://127.0.0.1:8000**

### Accessing the Dashboard

1. Open your browser to `http://127.0.0.1:8000`
2. View real-time statistics at the top
3. Use filters to narrow down trades
4. Click "Refresh" to manually update data

### API Endpoints

The dashboard also provides a REST API:

- `GET /api/health` - Health check
- `GET /api/trades` - Get trades with filtering and pagination
- `GET /api/statistics` - Get trading statistics
- `GET /api/symbols` - Get list of traded symbols

API documentation available at: **http://127.0.0.1:8000/docs**

## Database

### Location
The SQLite database is stored at `bot/trades.db`

### Schema

```sql
CREATE TABLE trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    order_id TEXT NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    price REAL NOT NULL,
    total_value REAL NOT NULL,
    pnl REAL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
```

### Querying Directly

```bash
sqlite3 trades.db "SELECT * FROM trades ORDER BY timestamp DESC LIMIT 10;"
```

## P&L Calculation

The system tracks position cost basis to calculate P&L:

- **BUY trades**: No P&L (opening/adding to position)
- **SELL trades**: P&L = (sell_price - avg_cost) × quantity

Example:
1. BUY 10 AAPL @ $100 → P&L: N/A
2. BUY 10 AAPL @ $102 → P&L: N/A (avg cost now $101)
3. SELL 10 AAPL @ $105 → P&L: $40 (($105 - $101) × 10)

## Disabling Monitoring

To run the bot without monitoring:

```python
# In main.py
ENABLE_MONITORING = False
ENABLE_DASHBOARD = False
```

This will skip all database operations and dashboard initialization.

## Dependencies

The monitoring system requires:
- `fastapi` - Web framework
- `uvicorn` - ASGI server

Install with:
```bash
pip install fastapi uvicorn
```

Or use the requirements file:
```bash
pip install -r requirements.txt
```

## Troubleshooting

### Dashboard not loading
- Check that port 8000 is not in use
- Verify FastAPI and uvicorn are installed
- Check logs for any startup errors

### Trades not being recorded
- Verify `ENABLE_MONITORING = True` in main.py
- Check that trades are actually being filled (look for "FILLED" in logs)
- Inspect `trades.db` directly with sqlite3

### Database locked errors
- Only one bot instance should run at a time
- Close any other connections to `trades.db`

## Future Enhancements

Potential improvements:
- Export trades to CSV/Excel
- Advanced charting and visualization
- Performance metrics (Sharpe ratio, max drawdown)
- Trade journal with notes
- Email/SMS alerts for significant events
- Multi-symbol portfolio tracking

