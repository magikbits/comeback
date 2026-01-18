"""
Angel One Data Feed

Fetches live market data from Angel One SmartAPI.
Uses polling-based approach to get LTP (Last Traded Price).
"""

import time
import logging
from typing import List, Dict, Optional
from SmartApi import SmartConnect
from core.event import Event, EventType
from utils.symbol_mapper import SymbolMapper

logger = logging.getLogger(__name__)


class AngelOneFeed:
    """
    Live market data feed from Angel One.
    
    Polls Angel One API at regular intervals to fetch latest prices
    and pushes TICK events to the event engine.
    """
    
    def __init__(self, engine, smart_api: SmartConnect, symbols: List[str], 
                 interval: float = 1.0):
        """
        Initialize Angel One data feed.
        
        Args:
            engine: Event engine instance
            smart_api: Authenticated SmartConnect instance
            symbols: List of symbols to track (e.g., ["NIFTY", "BANKNIFTY"])
            interval: Polling interval in seconds (default: 1.0)
        """
        self.engine = engine
        self.smart_api = smart_api
        self.symbols = symbols
        self.interval = interval
        self.active = False
        
        # Symbol mapper for token lookup
        self.symbol_mapper = SymbolMapper()
        
        # Prepare symbol data for API calls
        self.symbol_data: List[Dict[str, str]] = []
        for symbol in symbols:
            try:
                token, exchange, trading_symbol = self.symbol_mapper.get_token(symbol)
                self.symbol_data.append({
                    'symbol': symbol,
                    'token': token,
                    'exchange': exchange,
                    'trading_symbol': trading_symbol
                })
                logger.info(f"[AngelFeed] Added {symbol} ({trading_symbol}) to watchlist")
            except ValueError as e:
                logger.error(f"[AngelFeed] Failed to add {symbol}: {e}")
        
        if not self.symbol_data:
            raise ValueError("No valid symbols to track")
        
        logger.info(
            f"[AngelFeed] Initialized with {len(self.symbol_data)} symbols, "
            f"polling every {interval}s"
        )
    
    def start(self) -> None:
        """
        Start the data feed.
        
        Continuously polls Angel One API for latest prices and
        pushes TICK events to the engine.
        """
        self.active = True
        logger.info("[AngelFeed] 🚀 Starting live data feed...")
        
        error_count = 0
        max_errors = 5
        
        while self.active:
            try:
                # Fetch latest prices for all symbols
                for symbol_info in self.symbol_data:
                    if not self.active:
                        break
                    
                    symbol = symbol_info['symbol']
                    token = symbol_info['token']
                    exchange = symbol_info['exchange']
                    trading_symbol = symbol_info['trading_symbol']
                    
                    # Fetch LTP
                    ltp = self._fetch_ltp(exchange, trading_symbol, token)
                    
                    if ltp is not None:
                        # Create tick data
                        tick_data = {
                            'symbol': symbol,
                            'price': ltp,
                            'timestamp': time.time()
                        }
                        
                        # Push TICK event
                        event = Event(EventType.TICK, tick_data)
                        self.engine.put(event)
                        
                        logger.debug(f"[AngelFeed] {symbol}: ₹{ltp:.2f}")
                        
                        # Reset error count on success
                        error_count = 0
                    else:
                        logger.warning(f"[AngelFeed] Failed to fetch LTP for {symbol}")
                
                # Wait before next poll
                time.sleep(self.interval)
                
            except KeyboardInterrupt:
                logger.info("[AngelFeed] Received stop signal")
                break
                
            except Exception as e:
                error_count += 1
                logger.error(f"[AngelFeed] Error fetching data: {e}")
                
                if error_count >= max_errors:
                    logger.error(
                        f"[AngelFeed] Too many errors ({error_count}), stopping feed"
                    )
                    break
                
                # Wait a bit before retrying
                time.sleep(self.interval * 2)
        
        self.active = False
        logger.info("[AngelFeed] Data feed stopped")
    
    def _fetch_ltp(self, exchange: str, trading_symbol: str, token: str) -> Optional[float]:
        """
        Fetch Last Traded Price for a symbol.
        
        Args:
            exchange: Exchange code (e.g., "NSE")
            trading_symbol: Trading symbol (e.g., "Nifty 50")
            token: Angel One token
            
        Returns:
            LTP as float, or None if failed
        """
        try:
            response = self.smart_api.ltpData(exchange, trading_symbol, token)
            
            if response and response.get('status'):
                data = response.get('data', {})
                ltp = float(data.get('ltp', 0.0))
                return ltp if ltp > 0 else None
            else:
                error_msg = response.get('message', 'Unknown error') if response else 'No response'
                logger.debug(f"[AngelFeed] LTP fetch failed: {error_msg}")
                return None
                
        except Exception as e:
            logger.debug(f"[AngelFeed] Exception fetching LTP: {e}")
            return None
    
    def stop(self) -> None:
        """Stop the data feed."""
        logger.info("[AngelFeed] Stopping data feed...")
        self.active = False

