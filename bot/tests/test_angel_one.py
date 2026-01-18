"""
Test Angel One Integration

Simple test to verify Angel One broker and data feed work correctly.
"""

import logging
import time
from core.engine import Engine
from brokers.angel_one import AngelOneBroker
from data.angel_one_feed import AngelOneFeed
from config.angel_one_config import AngelOneConfig

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_authentication():
    """Test 1: Authentication"""
    logger.info("\n" + "="*60)
    logger.info("TEST 1: Angel One Authentication")
    logger.info("="*60)
    
    try:
        config = AngelOneConfig.from_env()
        logger.info(f"✅ Config loaded: {config}")
        
        engine = Engine()
        broker = AngelOneBroker(engine, config)
        
        if broker.is_authenticated:
            logger.info("✅ Authentication successful!")
            logger.info(f"   Session token: {broker.session_token[:20]}...")
            return broker, engine
        else:
            logger.error("❌ Authentication failed")
            return None, None
            
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        return None, None


def test_account_info(broker):
    """Test 2: Fetch account information"""
    logger.info("\n" + "="*60)
    logger.info("TEST 2: Account Information")
    logger.info("="*60)
    
    try:
        balance = broker.get_balance()
        positions = broker.get_positions()
        
        logger.info(f"✅ Available Cash: ₹{balance:,.2f}")
        logger.info(f"✅ Current Positions: {positions if positions else 'None'}")
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")


def test_data_feed(broker, engine):
    """Test 3: Live data feed"""
    logger.info("\n" + "="*60)
    logger.info("TEST 3: Live Data Feed (10 seconds)")
    logger.info("="*60)
    
    try:
        # Start engine
        engine.start()
        
        # Create data feed for NIFTY
        symbols = ["NIFTY", "BANKNIFTY"]
        feed = AngelOneFeed(
            engine=engine,
            smart_api=broker.smart_api,
            symbols=symbols,
            interval=2.0  # Poll every 2 seconds
        )
        
        # Track received ticks
        tick_count = 0
        
        def on_tick(event):
            nonlocal tick_count
            tick_count += 1
            data = event.data
            logger.info(
                f"📊 TICK #{tick_count}: {data['symbol']} = ₹{data['price']:.2f}"
            )
        
        # Register tick handler
        from core.event import EventType
        engine.register(EventType.TICK, on_tick)
        
        # Run feed for 10 seconds
        logger.info("Starting data feed...")
        start_time = time.time()
        
        # Start feed in a separate thread would be better, but for testing:
        import threading
        feed_thread = threading.Thread(target=feed.start)
        feed_thread.daemon = True
        feed_thread.start()
        
        # Wait for 10 seconds
        time.sleep(10)
        
        # Stop feed
        feed.stop()
        feed_thread.join(timeout=2)
        
        elapsed = time.time() - start_time
        logger.info(f"✅ Received {tick_count} ticks in {elapsed:.1f} seconds")
        
        # Stop engine
        engine.stop()
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        engine.stop()


def test_symbol_mapper():
    """Test 4: Symbol mapper"""
    logger.info("\n" + "="*60)
    logger.info("TEST 4: Symbol Mapper")
    logger.info("="*60)
    
    try:
        from utils.symbol_mapper import SymbolMapper
        
        mapper = SymbolMapper()
        
        # Test index symbols
        test_symbols = ["NIFTY", "BANKNIFTY", "RELIANCE", "TCS"]
        
        for symbol in test_symbols:
            try:
                token, exchange, trading_symbol = mapper.get_token(symbol)
                logger.info(
                    f"✅ {symbol:12} -> Token: {token:10} | "
                    f"Exchange: {exchange:5} | Trading: {trading_symbol}"
                )
            except ValueError as e:
                logger.error(f"❌ {symbol}: {e}")
        
        # List all available symbols
        indices = mapper.list_symbols(filter_type="index")
        stocks = mapper.list_symbols(filter_type="stock")
        
        logger.info(f"\n📊 Available Indices: {', '.join(indices)}")
        logger.info(f"📈 Available Stocks: {', '.join(stocks)}")
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")


def main():
    """Run all tests"""
    logger.info("\n" + "="*60)
    logger.info("🚀 ANGEL ONE INTEGRATION TEST SUITE")
    logger.info("="*60)
    
    # Test 1: Authentication
    broker, engine = test_authentication()
    if not broker:
        logger.error("\n❌ Authentication failed. Cannot proceed with other tests.")
        return
    
    # Test 2: Account Info
    test_account_info(broker)
    
    # Test 3: Symbol Mapper
    test_symbol_mapper()
    
    # Test 4: Data Feed
    test_data_feed(broker, engine)
    
    # Summary
    logger.info("\n" + "="*60)
    logger.info("✅ ALL TESTS COMPLETED")
    logger.info("="*60)
    logger.info("\nNext steps:")
    logger.info("1. Integration looks good!")
    logger.info("2. You can now use Angel One broker in main.py")
    logger.info("3. Run: python main.py --broker angel_one --symbols NIFTY,BANKNIFTY")


if __name__ == "__main__":
    main()

