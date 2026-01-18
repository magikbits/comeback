import time
import logging
from core.engine import Engine
from core.event import Event, EventType

# Configure logging for the test
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_engine():
    """
    Test the Event Engine with simulated market data.
    """
    # 1. Initialize Engine
    engine = Engine()
    
    # 2. Define some dummy handlers (subscribers)
    def on_tick(event):
        logger.info(f"[Strategy] Received Tick: {event.data['symbol']} @ ${event.data['price']}")
        
        # Simulating a strategy decision
        if event.data['price'] > 100:
            logger.info("[Strategy] Price > 100! Generating Signal...")
            signal = Event(EventType.SIGNAL, {'symbol': 'AAPL', 'action': 'BUY'})
            engine.put(signal)

    def on_signal(event):
        logger.info(f"[Execution] Received Signal: {event.data['action']} {event.data['symbol']}")

    # 3. Register handlers
    engine.register(EventType.TICK, on_tick)
    engine.register(EventType.SIGNAL, on_signal)

    # 4. Start Engine
    engine.start()

    # 5. Simulate data coming in (e.g., from a WebSocket)
    logger.info("--- Simulating Market Data ---")
    
    tick1 = Event(EventType.TICK, {'symbol': 'AAPL', 'price': 99.5})
    engine.put(tick1)
    time.sleep(1) # simulate delay
    
    tick2 = Event(EventType.TICK, {'symbol': 'AAPL', 'price': 105.0})
    engine.put(tick2)
    time.sleep(1)

    # 6. Stop Engine
    engine.stop()


if __name__ == "__main__":
    test_engine()

