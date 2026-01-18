# System Architecture

## Overview

Event-driven algorithmic trading bot with clean separation of concerns.

## High-Level Architecture

```
┌─────────────┐
│   Engine    │ ← Event-driven core (queue + handlers)
└──────┬──────┘
       │
   ┌───┴────┬─────────┬──────────┐
   │        │         │          │
┌──▼──┐  ┌──▼───┐  ┌──▼─────┐ ┌──▼────┐
│Feed │  │Broker│  │Strategy│ │Monitor│
└─────┘  └──────┘  └────────┘ └───────┘
```

## Core Components

### 1. Event Engine (`core/engine.py`)

Central message bus that coordinates all components.

**Responsibilities:**
- Event queue management
- Event distribution to handlers
- Component lifecycle management

**Event Types:**
- `TICK` - Market data updates
- `SIGNAL` - Strategy trading signals
- `ORDER` - Order execution requests/updates

**Key Methods:**
```python
def register_handler(event_type, handler)
def emit(event)
def start()
def stop()
```

### 2. Data Feeds (`data/`)

Push market data as TICK events.

**Implementations:**
- `LiveFeed` - Real-time data from broker
- `BacktestFeed` - Historical data replay

**Flow:**
```
Market Data → Feed → TICK Event → Engine → Strategy
```

### 3. Brokers (`brokers/`)

Execute orders and provide market data.

**Implementations:**
- `PaperBroker` - Simulated trading
- `AngelOneBroker` - Live trading on NSE/BSE

**Interface:**
```python
class Broker(ABC):
    def execute_order(order_request)
    def get_balance()
    def get_positions()
    def get_history(symbol, timeframe)
```

### 4. Strategies (`strategies/`)

Generate trading signals based on market data.

**Implementations:**
- `TrendFollowingStrategy` - EMA crossover with dynamic sizing
- `TestStrategy` - Simple mean reversion

**Flow:**
```
TICK Event → Strategy → Analysis → SIGNAL Event → Engine → Broker
```

**Base Class:**
```python
class Strategy(ABC):
    def on_tick(tick_event)
    def on_order(order_event)
```

### 5. Monitoring (`monitoring/`)

Records trades for analysis.

**Components:**
- `TradeRecorder` - Listens to ORDER events
- `Database` - Persistent storage
- `Dashboard` - Web interface

**Flow:**
```
ORDER Event (FILLED) → TradeRecorder → Database → Dashboard
```

## Event Flow

### Live Trading

```
1. LiveFeed receives market data
   ↓
2. Emits TICK event
   ↓
3. Strategy receives TICK
   ↓
4. Strategy analyzes and emits SIGNAL
   ↓
5. Broker receives SIGNAL
   ↓
6. Broker executes order
   ↓
7. Broker emits ORDER event (FILLED)
   ↓
8. TradeRecorder saves to database
```

### Backtesting

```
1. BacktestFeed loads historical data
   ↓
2. Replays as TICK events
   ↓
3. Strategy receives TICK (same as live)
   ↓
4. Strategy emits SIGNAL (same as live)
   ↓
5. PaperBroker simulates execution
   ↓
6. Results displayed at end
```

## Design Patterns

### 1. Event-Driven Architecture

**Benefits:**
- Loose coupling between components
- Easy to add new components
- Same code for live and backtest

**Implementation:**
- Central event queue
- Components register as handlers
- Asynchronous event processing

### 2. Strategy Pattern

**Benefits:**
- Easy to swap strategies
- Consistent interface
- Testable in isolation

**Implementation:**
- Abstract `Strategy` base class
- Concrete strategy implementations
- Strategy receives events, emits signals

### 3. Adapter Pattern

**Benefits:**
- Unified broker interface
- Easy to add new brokers
- Broker-agnostic strategies

**Implementation:**
- Abstract `Broker` base class
- Broker-specific adapters
- Common interface for all brokers

## Data Models

### Event

```python
@dataclass
class Event:
    type: EventType
    timestamp: datetime
    data: dict
```

### TickEvent

```python
@dataclass
class TickEvent(Event):
    symbol: str
    price: float
    volume: int
    open: float
    high: float
    low: float
    close: float
```

### SignalEvent

```python
@dataclass
class SignalEvent(Event):
    symbol: str
    signal_type: SignalType  # BUY, SELL
    quantity: int
    price: float
```

### OrderEvent

```python
@dataclass
class OrderEvent(Event):
    symbol: str
    side: OrderSide  # BUY, SELL
    quantity: int
    price: float
    status: OrderStatus  # PENDING, FILLED, REJECTED
```

## Configuration

### Environment Variables (`.env`)

```bash
ANGEL_ONE_API_KEY=...
ANGEL_ONE_CLIENT_CODE=...
ANGEL_ONE_PASSWORD=...
ANGEL_ONE_TOTP_SECRET=...
```

### Strategy Parameters

Defined in strategy class:
```python
self.ema_short = 20
self.ema_long = 50
self.stop_loss_pct = 0.02
self.take_profit_pct = 0.04
self.position_pct = 0.25
```

### Broker Configuration

```python
# Paper broker
paper_broker = PaperBroker(engine, initial_cash=100000)

# Angel One broker
angel_broker = AngelOneBroker(
    engine,
    api_key=os.getenv("ANGEL_ONE_API_KEY"),
    ...
)
```

## Extension Points

### Adding a New Strategy

1. Create class extending `Strategy`
2. Implement `on_tick()` and `on_order()`
3. Register with engine
4. Add to `main.py` strategy selection

### Adding a New Broker

1. Create class extending `Broker`
2. Implement required methods
3. Add authentication logic
4. Add to `main.py` broker selection

### Adding a New Indicator

1. Add to strategy class
2. Calculate in `on_tick()`
3. Use in signal generation

## Performance Considerations

### Event Queue

- In-memory queue (fast)
- Single-threaded (simple)
- Consider multiprocessing for high-frequency

### Database

- SQLite (lightweight)
- Indexed queries (fast lookups)
- Consider PostgreSQL for production

### Backtesting

- Load all data upfront (fast replay)
- Configurable speed (instant to real-time)
- Memory usage scales with data size

## Security

- Credentials in `.env` (not committed)
- TOTP for Angel One authentication
- Paper trading for testing
- Position limits to manage risk

