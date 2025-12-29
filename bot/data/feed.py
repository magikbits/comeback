import time
import random
import logging
from core.event import Event, EventType

logger = logging.getLogger(__name__)

class DataFeed:
    """
    Generates market data and pushes it to the Event Engine.
    """
    def __init__(self, engine, symbol='AAPL', interval=1.0):
        self.engine = engine
        self.symbol = symbol
        self.interval = interval # How fast to generate ticks (seconds)
        self.active = False

    def start_synthetic(self):
        """
        Starts generating fake random prices.
        Useful for testing without needing CSV files.
        """
        self.active = True
        logger.info(f"DataFeed started for {self.symbol}")
        
        # Start at $100
        price = 100.0
        
        while self.active:
            # 1. Math: Random Walk (Price moves -1.0 to +1.0 for more volatility)
            change = random.uniform(-1.0, 1.0)
            price += change
            
            # 2. Create the Payload
            tick_data = {
                'symbol': self.symbol,
                'price': round(price, 2),
                'timestamp': time.time()
            }
            
            # 3. Push Event
            event = Event(EventType.TICK, tick_data)
            self.engine.put(event)
            
            # 4. Wait
            time.sleep(self.interval)

    def stop(self):
        self.active = False