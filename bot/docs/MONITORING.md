# Monitoring & Dashboard Guide

The bot includes a comprehensive trade monitoring and dashboard system for tracking performance.

## Features

### Trade Recording
- ✅ Automatic recording of all executed trades
- ✅ P&L calculation with position tracking
- ✅ Persistent storage in SQLite database
- ✅ Non-intrusive (doesn't affect trading logic)

### Web Dashboard
- ✅ Real-time statistics (total trades, P&L, win rate)
- ✅ Trade history with pagination
- ✅ Filtering by symbol, side, date range
- ✅ Auto-refresh every 5 seconds
- ✅ Responsive, modern UI

## Quick Start

### Enable Monitoring

Edit `main.py`:

```python
ENABLE_MONITORING = True   # Enable trade recording
ENABLE_DASHBOARD = True    # Enable web dashboard
```

### Access Dashboard

When the bot is running, open your browser:

```
http://localhost:8000
```

## Dashboard Features

### Statistics Panel

Shows real-time metrics:
- **Total Trades**: Number of trades executed
- **Total P&L**: Overall profit/loss
- **Win Rate**: Percentage of profitable trades
- **Average P&L**: Average profit/loss per trade

### Trade History

Displays all trades with:
- Timestamp
- Symbol
- Side (BUY/SELL)
- Quantity
- Price
- Total Value
- P&L (for SELL orders)

### Filtering

Filter trades by:
- **Symbol**: Select specific symbol
- **Side**: BUY or SELL
- **Date Range**: From/To dates

### Pagination

Navigate through trades:
- 50 trades per page
- Previous/Next buttons
- Page number display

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

## How It Works

### 1. Trade Recording

```
ORDER Event (FILLED)
    ↓
TradeRecorder listens
    ↓
Calculate P&L (for SELL orders)
    ↓
Save to database
```

### 2. P&L Calculation

**For BUY orders:**
- Records cost basis
- Tracks position quantity
- No P&L yet

**For SELL orders:**
- Calculates P&L = (sell_price - avg_cost) × quantity
- Updates position
- Records P&L in database

### 3. Dashboard Updates

- FastAPI serves REST endpoints
- Frontend polls `/api/stats` and `/api/trades`
- Auto-refresh every 5 seconds

## API Endpoints

### GET /api/stats

Returns overall statistics:

```json
{
  "total_trades": 42,
  "total_pnl": 12500.50,
  "win_rate": 65.5,
  "avg_pnl": 297.63
}
```

### GET /api/trades

Returns paginated trade list:

```json
{
  "trades": [...],
  "total": 42,
  "page": 1,
  "page_size": 50
}
```

Query parameters:
- `symbol`: Filter by symbol
- `side`: Filter by BUY/SELL
- `from_date`: Start date
- `to_date`: End date
- `page`: Page number
- `page_size`: Items per page

## Database Schema

### trades table

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| timestamp | DATETIME | Trade execution time |
| symbol | TEXT | Symbol traded |
| side | TEXT | BUY or SELL |
| quantity | INTEGER | Number of shares |
| price | REAL | Execution price |
| total_value | REAL | quantity × price |
| pnl | REAL | Profit/loss (SELL only) |

Indexes:
- `idx_timestamp` - Fast date queries
- `idx_symbol` - Fast symbol filtering
- `idx_side` - Fast side filtering

## Configuration

### Database Location

Default: `trades.db` in bot directory

To change, edit `persistence/database.py`:

```python
DB_PATH = "path/to/your/trades.db"
```

### Dashboard Port

Default: `8000`

To change, edit `dashboard/server.py`:

```python
uvicorn.run(app, host="0.0.0.0", port=8000)
```

### Auto-refresh Interval

Default: 5 seconds

To change, edit `dashboard/static/index.html`:

```javascript
setInterval(loadStats, 5000);  // Change 5000 to desired ms
```

## Troubleshooting

### Dashboard Not Loading

**Problem:** Can't access http://localhost:8000

**Solutions:**
1. Check `ENABLE_DASHBOARD = True` in `main.py`
2. Verify port 8000 is not in use
3. Check firewall settings

### No Trades Showing

**Problem:** Dashboard shows 0 trades

**Solutions:**
1. Check `ENABLE_MONITORING = True` in `main.py`
2. Verify trades are being executed
3. Check `trades.db` file exists

### Database Locked

**Problem:** SQLite database locked error

**Solution:**
```bash
# Stop the bot
# Delete database
rm trades.db
# Restart bot (will recreate database)
```

## Next Steps

1. **Run the bot** with monitoring enabled
2. **Execute some trades** (backtest or paper trade)
3. **Open dashboard** at http://localhost:8000
4. **Analyze performance** using statistics and filters

