# Tests

Test suite for the trading bot.

## Running Tests

All tests should be run from the `bot/` directory:

```bash
cd bot/
```

### Test Angel One Integration

Tests authentication, data feed, and broker functionality:

```bash
python -m tests.test_angel_one
```

**Requirements:**
- Valid Angel One credentials in `.env`
- Active internet connection
- Market hours (for live data test)

### Test Trend Strategy

Tests the trend following strategy with simulated price patterns:

```bash
python -m tests.test_trend_strategy
```

**Tests:**
- Uptrend detection and buy signals
- Downtrend detection and sell signals
- Sideways market behavior
- Stop loss and take profit execution

### Test Event Engine

Tests the core event engine functionality:

```bash
python -m tests.test_engine
```

**Tests:**
- Event queue management
- Event handler registration
- Event distribution
- Multi-handler support

## Test Files

| File | Purpose | Dependencies |
|------|---------|--------------|
| `test_angel_one.py` | Angel One integration test | Angel One credentials |
| `test_trend_strategy.py` | Trend strategy test | None |
| `test_engine.py` | Event engine test | None |

## Adding New Tests

1. Create test file in `tests/` directory
2. Name it `test_*.py`
3. Import from parent modules:
   ```python
   from core.engine import Engine
   from brokers.paper import PaperBroker
   ```
4. Run with: `python -m tests.test_yourtest`

## Test Coverage

Current test coverage:
- ✅ Event Engine
- ✅ Angel One Broker
- ✅ Angel One Data Feed
- ✅ Trend Following Strategy
- ⏳ Paper Broker (manual testing only)
- ⏳ Backtest Feed (manual testing only)
- ⏳ Trade Recorder (manual testing only)

## Continuous Integration

To run all tests:

```bash
# Run all tests (when implemented)
python -m pytest tests/

# Or run individually
python -m tests.test_engine
python -m tests.test_trend_strategy
python -m tests.test_angel_one
```

## Troubleshooting

### Import Errors

**Problem:** `ModuleNotFoundError`

**Solution:** Make sure you're running from the `bot/` directory:
```bash
cd bot/
python -m tests.test_angel_one
```

### Angel One Test Fails

**Problem:** Authentication failed

**Solutions:**
1. Check `.env` file has correct credentials
2. Verify TOTP secret is correct
3. Ensure API key is active

### Strategy Test Fails

**Problem:** Unexpected behavior

**Solution:** Check strategy parameters in `strategies/trend_strategy.py`

