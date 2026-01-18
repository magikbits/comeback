# Backtesting Guide

Test your trading strategies against real historical market data from Angel One without risking any money.

## Quick Start

### Basic Backtest (Yesterday's Data)

```bash
python main.py \
  --mode backtest \
  --broker angel_one \
  --symbols NIFTY \
  --strategy trend \
  --timeframe FIVE_MINUTE
```

### Custom Date Range

```bash
python main.py \
  --mode backtest \
  --broker angel_one \
  --symbols NIFTY \
  --strategy trend \
  --from-date "2025-12-27 09:15" \
  --to-date "2025-12-27 15:30" \
  --timeframe ONE_MINUTE
```

### Multiple Symbols

```bash
python main.py \
  --mode backtest \
  --broker angel_one \
  --symbols NIFTY,BANKNIFTY,FINNIFTY \
  --strategy trend \
  --timeframe FIVE_MINUTE
```

## How It Works

```
1. Fetch historical data from Angel One API
2. Replay data as TICK events (like live trading)
3. Strategy executes trades on Paper Broker (simulated)
4. Display results: profit/loss, trades executed, etc.
```

## Command Line Options

| Option | Default | Description |
|--------|---------|-------------|
| `--mode` | `live` | Set to `backtest` |
| `--broker` | `paper` | Set to `angel_one` for real data |
| `--symbols` | `AAPL` | Comma-separated symbols |
| `--strategy` | `test` | Strategy to test |
| `--from-date` | Yesterday 09:15 | Start date "YYYY-MM-DD HH:MM" |
| `--to-date` | Today 15:30 | End date "YYYY-MM-DD HH:MM" |
| `--timeframe` | `ONE_MINUTE` | Candle interval |
| `--speed` | `0` (instant) | Replay speed (0=instant, 1=real-time) |

## Available Timeframes

- `ONE_MINUTE` - Most detailed, slower
- `FIVE_MINUTE` - Good balance ⭐ **Recommended**
- `FIFTEEN_MINUTE` - Faster, less data
- `THIRTY_MINUTE` - Even faster
- `ONE_HOUR` - Long-term strategies
- `ONE_DAY` - Daily candles

## Understanding Results

```
============================================================
   📊 BACKTEST RESULTS
============================================================
   Initial Cash:  ₹500,000.00
   Final Cash:    ₹396,125.00
   Positions:     {'NIFTY': 4}
   Profit/Loss:   ₹-103,875.00 (-20.77%) ❌
============================================================
```

**Metrics:**
- **Initial Cash**: Starting capital (₹500,000)
- **Final Cash**: Cash after all trades
- **Positions**: Open positions at end
- **Profit/Loss**: Total P&L and percentage

## Best Practices

### 1. Start Small
Test just 1 day first to verify everything works.

### 2. Use Appropriate Timeframes
- **1-minute**: Very detailed, slow, lots of data
- **5-minute**: Good balance for intraday ⭐
- **15-minute**: Faster, good for swing trading
- **1-hour/1-day**: Long-term strategies

### 3. Test Multiple Market Conditions
```bash
# Trending day
--from-date "2025-12-20 09:15" --to-date "2025-12-20 15:30"

# Choppy day
--from-date "2025-12-21 09:15" --to-date "2025-12-21 15:30"
```

### 4. Watch Strategy Decisions (Slow Replay)
```bash
--speed 10  # 10x speed (1 minute = 6 seconds)
```

## Limitations

### Angel One API
- Historical data limited to recent months
- Rate limits apply
- Market hours only: 9:15 AM - 3:30 PM IST

### Backtest Assumptions
- **No slippage**: Assumes perfect fills at exact prices
- **No market impact**: Your orders don't move the market
- **Perfect data**: Real trading has gaps, delays, errors
- **Overfitting risk**: Past performance ≠ future results

## Troubleshooting

### "No data loaded"
- Check date range (must be past dates)
- Ensure market was open on those dates
- Verify symbol names are correct

### "Rate limit exceeded"
- Reduce date range
- Use larger timeframes (FIVE_MINUTE vs ONE_MINUTE)
- Wait a few minutes and retry

### "Authentication failed"
- Check `.env` file has correct credentials
- Run `python -m tests.test_angel_one` to verify

### Strategy not trading
- Check logs for strategy decisions
- Verify strategy parameters
- Try different date ranges

## Next Steps

1. **Backtest thoroughly** - Test multiple periods, symbols, timeframes
2. **Analyze results** - Look for patterns, winning/losing trades
3. **Optimize strategy** - Adjust parameters based on results
4. **Paper trade** - Test with live data but simulated orders
5. **Go live** - Start with small position sizes

**Always backtest before live trading!**

