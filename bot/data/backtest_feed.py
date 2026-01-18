"""
Backtest Data Feed

Replays historical market data as TICK events for backtesting.
Can use data from Angel One or CSV files.
"""

import time
import logging
from typing import List, Dict, Optional
from datetime import datetime
from core.event import Event, EventType

logger = logging.getLogger(__name__)


class BacktestFeed:
    """
    Replays historical data for backtesting.
    
    Fetches historical candle data and replays it as TICK events,
    allowing strategies to be tested against real market data.
    """
    
    def __init__(self, engine, broker, symbols: List[str], 
                 from_date: str, to_date: str, 
                 timeframe: str = "ONE_MINUTE",
                 speed: float = 1.0):
        """
        Initialize backtest data feed.
        
        Args:
            engine: Event engine instance
            broker: Broker instance (to fetch historical data)
            symbols: List of symbols to backtest
            from_date: Start date "YYYY-MM-DD HH:MM"
            to_date: End date "YYYY-MM-DD HH:MM"
            timeframe: Candle interval (ONE_MINUTE, FIVE_MINUTE, etc.)
            speed: Playback speed multiplier (1.0 = real-time, 0 = instant)
        """
        self.engine = engine
        self.broker = broker
        self.symbols = symbols
        self.from_date = from_date
        self.to_date = to_date
        self.timeframe = timeframe
        self.speed = speed
        self.active = False
        
        # Historical data storage
        self.historical_data: Dict[str, List[dict]] = {}
        
        logger.info(
            f"[BacktestFeed] Initialized for {len(symbols)} symbols "
            f"from {from_date} to {to_date}"
        )
    
    def load_data(self) -> bool:
        """
        Load historical data for all symbols.
        
        Returns:
            True if data loaded successfully, False otherwise
        """
        logger.info("[BacktestFeed] Loading historical data...")
        
        for symbol in self.symbols:
            try:
                # Fetch historical data from broker
                candles = self.broker.get_history(
                    symbol=symbol,
                    timeframe=self.timeframe,
                    from_date=self.from_date,
                    to_date=self.to_date
                )
                
                if not candles:
                    logger.warning(f"[BacktestFeed] No data for {symbol}")
                    continue
                
                self.historical_data[symbol] = candles
                logger.info(
                    f"[BacktestFeed] Loaded {len(candles)} candles for {symbol}"
                )
                
            except Exception as e:
                logger.error(f"[BacktestFeed] Failed to load {symbol}: {e}")
                return False
        
        if not self.historical_data:
            logger.error("[BacktestFeed] No historical data loaded!")
            return False
        
        total_candles = sum(len(candles) for candles in self.historical_data.values())
        logger.info(f"[BacktestFeed] ✅ Loaded {total_candles} total candles")
        return True
    
    def start(self) -> None:
        """
        Start replaying historical data.
        
        Replays candles as TICK events in chronological order.
        """
        if not self.historical_data:
            logger.error("[BacktestFeed] No data to replay! Call load_data() first.")
            return
        
        self.active = True
        logger.info("[BacktestFeed] 🚀 Starting backtest replay...")
        
        # Merge all candles into a single timeline
        all_candles = []
        for symbol, candles in self.historical_data.items():
            for candle in candles:
                all_candles.append({
                    'symbol': symbol,
                    'timestamp': candle['timestamp'],
                    'open': candle['open'],
                    'high': candle['high'],
                    'low': candle['low'],
                    'close': candle['close'],
                    'volume': candle['volume']
                })
        
        # Sort by timestamp
        all_candles.sort(key=lambda x: x['timestamp'])
        
        logger.info(f"[BacktestFeed] Replaying {len(all_candles)} candles...")
        
        # Replay candles
        start_time = time.time()
        prev_timestamp = None
        
        for i, candle in enumerate(all_candles):
            if not self.active:
                break
            
            # Calculate delay based on speed
            if self.speed > 0 and prev_timestamp:
                time_diff = (candle['timestamp'] - prev_timestamp).total_seconds()
                delay = time_diff / self.speed
                if delay > 0:
                    time.sleep(min(delay, 1.0))  # Cap at 1 second

            # Send TICK event with close price
            tick_data = {
                'symbol': candle['symbol'],
                'price': candle['close'],
                'timestamp': candle['timestamp'].timestamp(),
                'open': candle['open'],
                'high': candle['high'],
                'low': candle['low'],
                'volume': candle['volume']
            }

            event = Event(EventType.TICK, tick_data)
            self.engine.put(event)

            # Also send BAR event for end-of-period strategies (like ETF rotation)
            bar_data = {
                'symbol': candle['symbol'],
                'timestamp': candle['timestamp'].timestamp(),
                'open': candle['open'],
                'high': candle['high'],
                'low': candle['low'],
                'close': candle['close'],
                'volume': candle['volume']
            }
            bar_event = Event(EventType.BAR, bar_data)
            self.engine.put(bar_event)

            # Small delay to allow event processing (even in instant mode)
            # This prevents flooding the queue and duplicate orders
            time.sleep(0.001)  # 1ms delay between events
            
            # Progress logging
            if (i + 1) % 100 == 0 or (i + 1) == len(all_candles):
                progress = (i + 1) / len(all_candles) * 100
                logger.info(
                    f"[BacktestFeed] Progress: {i+1}/{len(all_candles)} "
                    f"({progress:.1f}%) - {candle['symbol']} @ ₹{candle['close']:.2f}"
                )
            
            prev_timestamp = candle['timestamp']
        
        elapsed = time.time() - start_time
        logger.info(
            f"[BacktestFeed] ✅ Backtest complete! "
            f"Replayed {len(all_candles)} candles in {elapsed:.1f}s"
        )
        
        self.active = False
    
    def stop(self) -> None:
        """Stop the backtest replay."""
        logger.info("[BacktestFeed] Stopping backtest...")
        self.active = False

