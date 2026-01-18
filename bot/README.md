# Algo Trading Bot

An event-driven algorithmic trading bot for Indian stock markets with Angel One integration.

## Features

- ✅ **Event-Driven Architecture** - Clean separation of concerns
- ✅ **Angel One Integration** - Live trading on NSE/BSE
- ✅ **Backtesting** - Test strategies with real historical data
- ✅ **Paper Trading** - Simulated trading for testing
- ✅ **Multiple Strategies** - Trend following, mean reversion, etc.
- ✅ **Web Dashboard** - Real-time monitoring and analytics
- ✅ **Trade Recording** - Persistent storage of all trades
- ✅ **Dynamic Position Sizing** - Risk-based position management

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Angel One Credentials

```bash
cp .env.example .env
# Edit .env with your Angel One credentials
```

### 3. Test the Setup

```bash
python -m tests.test_angel_one
```

### 4. Run a Backtest

```bash
python main.py \
  --mode backtest \
  --broker angel_one \
  --symbols NIFTY \
  --strategy trend \
  --timeframe FIVE_MINUTE
```

### 5. Paper Trade (Simulated)

```bash
python main.py \
  --broker paper \
  --symbols NIFTY \
  --strategy trend
```

### 6. Live Trade (Real Money!)

```bash
python main.py \
  --broker angel_one \
  --symbols NIFTY \
  --strategy trend
```

## Project Structure

```
bot/
├── core/              # Event engine and base classes
├── brokers/           # Broker implementations (Paper, Angel One)
├── data/              # Data feeds (live, backtest)
├── strategies/        # Trading strategies
├── monitoring/        # Trade recording
├── dashboard/         # Web dashboard
├── persistence/       # Database layer
├── utils/             # Utilities (symbol mapper, etc.)
├── config/            # Configuration
├── tests/             # Test suite
└── docs/              # Documentation
```

## Documentation

- **[Setup Guide](docs/SETUP.md)** - Installation and configuration
- **[Backtesting Guide](docs/BACKTESTING.md)** - How to backtest strategies
- **[Monitoring Guide](docs/MONITORING.md)** - Dashboard and trade recording
- **[Architecture](docs/ARCHITECTURE.md)** - System design and components

## Available Strategies

### Trend Following Strategy
- Uses EMA crossover (20/50)
- Dynamic position sizing (25% of capital)
- Stop loss (2%) and take profit (4%)
- Suitable for trending markets

### Test Strategy
- Simple mean reversion
- Fixed position size
- For testing purposes only

## Command Line Options

| Option | Default | Description |
|--------|---------|-------------|
| `--mode` | `live` | Mode: `live` or `backtest` |
| `--broker` | `paper` | Broker: `paper` or `angel_one` |
| `--symbols` | `AAPL` | Comma-separated symbols |
| `--strategy` | `test` | Strategy: `test` or `trend` |
| `--timeframe` | `ONE_MINUTE` | Candle interval (backtest only) |
| `--from-date` | Yesterday 09:15 | Start date (backtest only) |
| `--to-date` | Today 15:30 | End date (backtest only) |
| `--speed` | `0` | Replay speed (backtest only) |

## Supported Symbols

### Indices
- NIFTY, NIFTY50
- BANKNIFTY, NIFTYBANK
- FINNIFTY
- MIDCPNIFTY

### Stocks
- RELIANCE, TCS, INFY
- HDFCBANK, ICICIBANK, SBIN
- BHARTIARTL, ITC, KOTAKBANK, LT

## Dashboard

Access the web dashboard at `http://localhost:8000` when the bot is running.

Features:
- Real-time trade statistics
- P&L tracking
- Trade history with filtering
- Auto-refresh every 5 seconds

## Safety Features

- **Paper Trading** - Test without risk
- **Backtesting** - Validate with historical data
- **Position Limits** - Configurable position sizing
- **Stop Loss** - Automatic risk management
- **Trade Recording** - Full audit trail

## License

MIT

## Disclaimer

**This software is for educational purposes only. Trading involves risk. Always test thoroughly before live trading.**

