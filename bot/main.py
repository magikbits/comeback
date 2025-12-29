import time
import logging
from core.engine import Engine
from brokers.paper import PaperBroker
from data.feed import DataFeed
from strategies.test_strategy import TestStrategy
from persistence.database import Database
from monitoring.trade_recorder import TradeRecorder
from dashboard.server import DashboardServer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Configuration
ENABLE_MONITORING = True  # Set to False to disable trade recording
ENABLE_DASHBOARD = True   # Set to False to disable web dashboard
DASHBOARD_HOST = "127.0.0.1"
DASHBOARD_PORT = 8000

def main():
    # 1. Initialize the Kernel (Event Engine)
    engine = Engine()
    engine.start() # Starts the background listener thread

    # 2. Initialize the Hardware (Broker)
    # We start with $100,000 cash
    broker = PaperBroker(engine, initial_cash=100000.0)

    # 3. Initialize the Logic (Strategy)
    strategy = TestStrategy(engine)
    strategy.start() # Registers the strategy to listen to events

    # 4. Initialize Monitoring System (Optional)
    database = None
    trade_recorder = None
    dashboard = None

    if ENABLE_MONITORING:
        try:
            # Initialize database
            database = Database(db_path="trades.db")
            logger.info("Database initialized for trade recording")

            # Initialize trade recorder
            trade_recorder = TradeRecorder(engine, database, enabled=True)
            logger.info("Trade recorder initialized")

            # Initialize web dashboard
            if ENABLE_DASHBOARD:
                dashboard = DashboardServer(
                    database=database,
                    host=DASHBOARD_HOST,
                    port=DASHBOARD_PORT,
                    enabled=True
                )
                dashboard.start()
                logger.info(f"Dashboard available at http://{DASHBOARD_HOST}:{DASHBOARD_PORT}")
        except Exception as e:
            logger.error(f"Failed to initialize monitoring system: {e}", exc_info=True)
            logger.warning("Continuing without monitoring...")

    # 5. Initialize the Pulse (Data Feed)
    # Generates a random tick every 0.5 seconds
    feed = DataFeed(engine, symbol="AAPL", interval=0.5)

    print("==========================================")
    print("   ALGO TRADING BOT - STARTED")
    if ENABLE_DASHBOARD:
        print(f"   Dashboard: http://{DASHBOARD_HOST}:{DASHBOARD_PORT}")
    print("   Press Ctrl+C to stop")
    print("==========================================")

    try:
        # Start the data feed (This blocks the main thread)
        feed.start_synthetic()
    except KeyboardInterrupt:
        print("\n[System] Stopping bot...")

        # Cleanup
        feed.stop()
        engine.stop()

        if dashboard:
            dashboard.stop()

        if database:
            database.close()

        print("[System] Bot shutdown complete.")

if __name__ == "__main__":
    main()