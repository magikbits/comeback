# Setup Guide

## Prerequisites

- Python 3.8+
- Angel One trading account
- Angel One SmartAPI credentials

## Installation

### 1. Clone Repository

```bash
cd comeback/bot
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Angel One Credentials

#### Get Your Credentials

1. Go to [Angel One SmartAPI](https://smartapi.angelbroking.com/)
2. Create an app to get **API Key**
3. Note your **Client Code** (your Angel One login ID)
4. Enable **External TOTP** in settings to get **TOTP Secret**

#### Create .env File

```bash
cp .env.example .env
```

Edit `.env` and add your credentials:

```bash
ANGEL_ONE_API_KEY=your_api_key_here
ANGEL_ONE_CLIENT_CODE=your_client_code_here
ANGEL_ONE_PASSWORD=your_password_here
ANGEL_ONE_TOTP_SECRET=your_totp_secret_here
```

**Security Note:** Never commit `.env` to version control!

### 4. Test the Setup

```bash
python -m tests.test_angel_one
```

You should see:
- ✅ Authentication successful
- ✅ Account info fetched
- ✅ Symbol mapper working
- ✅ Live data feed working

## Configuration

### Initial Capital

Edit `main.py` to change initial capital:

```python
# For backtesting
initial_cash = 500000  # ₹5,00,000

# For paper trading
paper_broker = PaperBroker(engine, initial_cash=100000)
```

### Strategy Parameters

Edit `strategies/trend_strategy.py`:

```python
self.ema_short = 20      # Short EMA window
self.ema_long = 50       # Long EMA window
self.stop_loss_pct = 0.02    # 2% stop loss
self.take_profit_pct = 0.04  # 4% take profit
self.position_pct = 0.25     # 25% of capital per trade
```

### Monitoring & Dashboard

Edit `main.py`:

```python
ENABLE_MONITORING = True   # Enable trade recording
ENABLE_DASHBOARD = True    # Enable web dashboard
```

## Supported Symbols

### Indices
- `NIFTY`, `NIFTY50` - NIFTY 50 Index
- `BANKNIFTY`, `NIFTYBANK` - Bank NIFTY Index
- `FINNIFTY` - Financial Services Index
- `MIDCPNIFTY` - Mid Cap Index

### Stocks
- `RELIANCE` - Reliance Industries
- `TCS` - Tata Consultancy Services
- `INFY` - Infosys
- `HDFCBANK` - HDFC Bank
- `ICICIBANK` - ICICI Bank
- `SBIN` - State Bank of India
- `BHARTIARTL` - Bharti Airtel
- `ITC` - ITC Limited
- `KOTAKBANK` - Kotak Mahindra Bank
- `LT` - Larsen & Toubro

### Adding New Symbols

Edit `utils/symbol_mapper.py`:

```python
INDEX_MAPPINGS: Dict[str, Tuple[str, str, str]] = {
    "NEWSYMBOL": ("token", "NSE", "NEWSYMBOL-EQ"),
}
```

To find the token, use Angel One's symbol search API or check their documentation.

## Troubleshooting

### Authentication Failed

**Problem:** Can't connect to Angel One

**Solutions:**
1. Verify credentials in `.env`
2. Check TOTP secret is correct
3. Ensure API key is active
4. Try regenerating TOTP secret
5. Run `python -m tests.test_angel_one` to diagnose

### Import Errors

**Problem:** `ModuleNotFoundError`

**Solution:**
```bash
pip install -r requirements.txt
```

### Symbol Not Found

**Problem:** `ValueError: Symbol 'XYZ' not found`

**Solution:**
1. Check symbol name spelling
2. Add symbol to `symbol_mapper.py`
3. Use `list_symbols()` to see available symbols

### Rate Limit Exceeded

**Problem:** Too many API requests

**Solutions:**
1. Reduce backtest date range
2. Use larger timeframes (5-min vs 1-min)
3. Wait a few minutes before retrying

### Database Locked

**Problem:** SQLite database locked

**Solution:**
```bash
rm trades.db  # Delete and recreate
```

## Next Steps

1. ✅ **Test Setup** - Run `python -m tests.test_angel_one`
2. 📊 **Backtest** - Test strategies with historical data
3. 🧪 **Paper Trade** - Test with live data, simulated orders
4. 💰 **Live Trade** - Start small with real money

See [Backtesting Guide](BACKTESTING.md) for next steps.

