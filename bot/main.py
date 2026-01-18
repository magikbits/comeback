import time
import logging
import argparse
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
ENABLE_DASHBOARD = False   # Set to False to disable web dashboard
DASHBOARD_HOST = "127.0.0.1"
DASHBOARD_PORT = 8000


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description='Algo Trading Bot')

    parser.add_argument(
        '--mode',
        type=str,
        choices=['live', 'backtest'],
        default='live',
        help='Trading mode: live or backtest (default: live)'
    )

    parser.add_argument(
        '--broker',
        type=str,
        choices=['paper', 'angel_one'],
        default='paper',
        help='Broker to use (default: paper)'
    )

    parser.add_argument(
        '--symbols',
        type=str,
        default='AAPL',
        help='Comma-separated list of symbols to trade (default: AAPL)'
    )

    parser.add_argument(
        '--interval',
        type=float,
        default=0.5,
        help='Data feed polling interval in seconds (default: 0.5)'
    )

    parser.add_argument(
        '--strategy',
        type=str,
        choices=['test', 'trend', 'etf'],
        default='test',
        help='Strategy to use: test, trend (EMA crossover), etf (rotation strategy) (default: test)'
    )

    # Backtest-specific arguments
    parser.add_argument(
        '--from-date',
        type=str,
        help='Backtest start date: YYYY-MM-DD HH:MM (default: yesterday 09:15)'
    )

    parser.add_argument(
        '--to-date',
        type=str,
        help='Backtest end date: YYYY-MM-DD HH:MM (default: today 15:30)'
    )

    parser.add_argument(
        '--timeframe',
        type=str,
        choices=['ONE_MINUTE', 'THREE_MINUTE', 'FIVE_MINUTE', 'TEN_MINUTE',
                 'FIFTEEN_MINUTE', 'THIRTY_MINUTE', 'ONE_HOUR', 'ONE_DAY'],
        default='ONE_MINUTE',
        help='Candle timeframe for backtest (default: ONE_MINUTE)'
    )

    parser.add_argument(
        '--speed',
        type=float,
        default=0,
        help='Backtest replay speed (0=instant, 1=real-time, 2=2x, etc.)'
    )

    return parser.parse_args()


def main():
    # Parse command line arguments
    args = parse_args()

    # Parse symbols
    symbols = [s.strip() for s in args.symbols.split(',')]

    # 1. Initialize the Kernel (Event Engine)
    engine = Engine()
    engine.start()  # Starts the background listener thread

    # 2. Initialize the Hardware (Broker)
    broker = None
    feed = None

    # Determine mode
    if args.mode == 'backtest':
        logger.info("📊 BACKTEST MODE - Using historical data")

        # For backtest, we need Angel One broker to fetch historical data
        # But we'll use Paper broker for simulated order execution
        try:
            from brokers.angel_one import AngelOneBroker
            from data.backtest_feed import BacktestFeed
            from config.angel_one_config import AngelOneConfig
            from datetime import datetime, timedelta

            # Initialize Angel One broker (for data fetching only, not for orders)
            config = AngelOneConfig.from_env()
            data_broker = AngelOneBroker(engine, config, enable_trading=False)

            # Use Paper broker for order execution
            broker = PaperBroker(engine, initial_cash=500000.0)

            # Set default dates if not provided
            if not args.from_date:
                yesterday = datetime.now() - timedelta(days=1)
                args.from_date = yesterday.strftime("%Y-%m-%d 09:15")
            if not args.to_date:
                today = datetime.now()
                args.to_date = today.strftime("%Y-%m-%d 15:30")

            # Create backtest feed
            feed = BacktestFeed(
                engine=engine,
                broker=data_broker,
                symbols=symbols,
                from_date=args.from_date,
                to_date=args.to_date,
                timeframe=args.timeframe,
                speed=args.speed
            )

            # Load historical data
            if not feed.load_data():
                logger.error("Failed to load historical data!")
                return

            logger.info(f"✅ Backtest initialized")
            logger.info(f"📊 Period: {args.from_date} to {args.to_date}")
            logger.info(f"📈 Symbols: {', '.join(symbols)}")
            logger.info(f"⏱️  Timeframe: {args.timeframe}")

        except Exception as e:
            logger.error(f"❌ Failed to initialize backtest: {e}")
            import traceback
            traceback.print_exc()
            return

    elif args.broker == 'paper':
        logger.info("🎮 Using PAPER BROKER (simulated trading)")
        broker = PaperBroker(engine, initial_cash=500000.0)

        # Paper feed (synthetic data)
        feed = DataFeed(engine, symbol=symbols[0], interval=args.interval)

    elif args.broker == 'angel_one':
        logger.info("📡 Using ANGEL ONE BROKER (live trading)")

        try:
            from brokers.angel_one import AngelOneBroker
            from data.angel_one_feed import AngelOneFeed
            from config.angel_one_config import AngelOneConfig

            # Load config and initialize broker
            config = AngelOneConfig.from_env()
            broker = AngelOneBroker(engine, config)

            # Angel One feed (live data)
            feed = AngelOneFeed(
                engine=engine,
                smart_api=broker.smart_api,
                symbols=symbols,
                interval=args.interval
            )

            logger.info(f"✅ Angel One broker initialized")
            logger.info(f"📊 Tracking symbols: {', '.join(symbols)}")

        except Exception as e:
            logger.error(f"❌ Failed to initialize Angel One: {e}")
            logger.info("Falling back to paper broker...")
            broker = PaperBroker(engine, initial_cash=100000.0)
            feed = DataFeed(engine, symbol=symbols[0], interval=args.interval)

    # 3. Initialize the Logic (Strategy)
    if args.strategy == 'test':
        strategy = TestStrategy(engine)
    elif args.strategy == 'trend':
        from strategies.trend_strategy import TrendFollowingStrategy
        strategy = TrendFollowingStrategy(engine, broker=broker)
    elif args.strategy == 'etf':
        from strategies.etf_rotation_strategy import ETFRotationStrategy
        strategy = ETFRotationStrategy(engine, broker=broker)
    else:
        strategy = TestStrategy(engine)

    strategy.start()  # Registers the strategy to listen to events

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

    # 5. Print startup info
    print("\n" + "="*60)
    if args.mode == 'backtest':
        print("   📊 ALGO TRADING BOT - BACKTEST MODE")
    else:
        print("   🤖 ALGO TRADING BOT - LIVE MODE")
    print("="*60)
    print(f"   Mode:     {args.mode.upper()}")
    print(f"   Broker:   {args.broker.upper()}")
    print(f"   Strategy: {args.strategy.upper()}")
    print(f"   Symbols:  {', '.join(symbols)}")

    if args.mode == 'backtest':
        print(f"   Period:   {args.from_date} to {args.to_date}")
        print(f"   Timeframe: {args.timeframe}")
        print(f"   Speed:    {'Instant' if args.speed == 0 else f'{args.speed}x'}")
    else:
        print(f"   Interval: {args.interval}s")

    if ENABLE_DASHBOARD:
        print(f"   Dashboard: http://{DASHBOARD_HOST}:{DASHBOARD_PORT}")
    print("="*60)
    print("   Press Ctrl+C to stop")
    print("="*60 + "\n")

    try:
        # Start the data feed (This blocks the main thread)
        if args.mode == 'backtest':
            feed.start()  # Backtest feed
        elif args.broker == 'paper':
            feed.start_synthetic()  # Paper feed
        else:
            feed.start()  # Angel One live feed

        # Print final results for backtest
        if args.mode == 'backtest':
            initial_cash = 500000.0  # Match the initial cash from broker initialization
            final_cash = broker.get_balance()
            positions = broker.get_positions()

            # Calculate position values using latest prices from historical data
            position_value = 0
            position_details = []
            for symbol, qty in positions.items():
                if qty > 0:
                    # Get latest price from backtest feed's historical data
                    if symbol in feed.historical_data and feed.historical_data[symbol]:
                        latest_candle = feed.historical_data[symbol][-1]
                        latest_price = latest_candle['close']
                        value = qty * latest_price
                        position_value += value
                        position_details.append(f"{symbol}: {qty} @ ₹{latest_price:.2f} = ₹{value:,.2f}")

            total_portfolio_value = final_cash + position_value
            profit = total_portfolio_value - initial_cash
            profit_pct = (profit / initial_cash) * 100

            print("\n" + "="*60)
            print("   📊 BACKTEST RESULTS")
            print("="*60)
            print(f"   Initial Cash:     ₹{initial_cash:,.2f}")
            print(f"   Final Cash:       ₹{final_cash:,.2f}")
            print(f"   Position Value:   ₹{position_value:,.2f}")
            print(f"   Total Portfolio:  ₹{total_portfolio_value:,.2f}")
            print(f"   Positions:        {positions}")
            if position_details:
                print(f"\n   Position Details:")
                for detail in position_details:
                    print(f"     • {detail}")

            if profit > 0:
                print(f"\n   Profit/Loss:      ₹{profit:,.2f} (+{profit_pct:.2f}%) ✅")
            else:
                print(f"\n   Profit/Loss:      ₹{profit:,.2f} ({profit_pct:.2f}%) ❌")
            print("="*60)

    except KeyboardInterrupt:
        print("\n[System] Stopping bot...")

        # Cleanup
        if feed:
            feed.stop()
        engine.stop()

        if dashboard:
            dashboard.stop()

        if database:
            database.close()

        print("[System] Bot shutdown complete.")

if __name__ == "__main__":
    main()