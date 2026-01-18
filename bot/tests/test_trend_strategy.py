"""
Test and analyze the Trend Following Strategy performance.
This script simulates the strategy on different price patterns.
"""
import logging
import time
from core.engine import Engine
from core.event import Event, EventType
from strategies.trend_strategy import TrendFollowingStrategy
from brokers.paper import PaperBroker

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def simulate_price_pattern(engine, pattern_name, prices):
    """Simulate a series of price ticks."""
    logger.info(f"\n{'='*60}")
    logger.info(f"Testing Pattern: {pattern_name}")
    logger.info(f"{'='*60}")
    
    for i, price in enumerate(prices):
        tick_data = {
            'symbol': 'TEST',
            'price': price,
            'timestamp': time.time()
        }
        event = Event(EventType.TICK, tick_data)
        engine.put(event)
        time.sleep(0.05)  # Small delay to process events
    
    time.sleep(0.5)  # Wait for final processing

def main():
    print("\n" + "="*70)
    print("  TREND FOLLOWING STRATEGY - BACKTEST ANALYSIS")
    print("="*70)
    
    # Initialize components
    engine = Engine()
    broker = PaperBroker(engine, initial_cash=10000.0)
    strategy = TrendFollowingStrategy(engine)
    
    # Start engine and strategy
    engine.start()
    strategy.start()
    
    logger.info(f"\nInitial Cash: ${broker.cash:.2f}")
    logger.info(f"Strategy: EMA({strategy.short_window}/{strategy.long_window})")
    logger.info(f"Risk Management: Stop Loss={strategy.stop_loss_pct*100}%, Take Profit={strategy.take_profit_pct*100}%")
    
    # Test Pattern 1: Strong Uptrend (Should profit)
    uptrend = [100 + i*0.5 for i in range(100)]  # Gradual rise from 100 to 150
    simulate_price_pattern(engine, "STRONG UPTREND", uptrend)
    
    logger.info(f"\nAfter Uptrend - Cash: ${broker.cash:.2f}, Holdings: {broker.positions.get('TEST', 0)}")
    
    # Test Pattern 2: Strong Downtrend (Should trigger stop loss)
    downtrend = [150 - i*0.5 for i in range(100)]  # Gradual fall from 150 to 100
    simulate_price_pattern(engine, "STRONG DOWNTREND", downtrend)
    
    logger.info(f"\nAfter Downtrend - Cash: ${broker.cash:.2f}, Holdings: {broker.positions.get('TEST', 0)}")
    
    # Test Pattern 3: Sideways/Choppy (Should avoid or minimal trades)
    import random
    random.seed(42)
    sideways = [100 + random.uniform(-2, 2) for _ in range(100)]
    simulate_price_pattern(engine, "SIDEWAYS/CHOPPY", sideways)
    
    logger.info(f"\nAfter Sideways - Cash: ${broker.cash:.2f}, Holdings: {broker.positions.get('TEST', 0)}")

    # Test Pattern 4: V-Shape Recovery (Buy dip, sell high)
    v_shape = [100 - i*0.3 for i in range(50)] + [70 + i*0.4 for i in range(50)]
    simulate_price_pattern(engine, "V-SHAPE RECOVERY", v_shape)

    logger.info(f"\nAfter V-Shape - Cash: ${broker.cash:.2f}, Holdings: {broker.positions.get('TEST', 0)}")

    # Final Summary
    print("\n" + "="*70)
    print("  FINAL RESULTS")
    print("="*70)

    initial_cash = 10000.0
    final_cash = broker.cash
    holdings_value = broker.positions.get('TEST', 0) * v_shape[-1]  # Last price
    total_value = final_cash + holdings_value
    profit = total_value - initial_cash
    profit_pct = (profit / initial_cash) * 100

    print(f"\nInitial Capital:    ${initial_cash:.2f}")
    print(f"Final Cash:         ${final_cash:.2f}")
    print(f"Holdings Value:     ${holdings_value:.2f} ({broker.positions.get('TEST', 0)} shares)")
    print(f"Total Portfolio:    ${total_value:.2f}")
    print(f"Profit/Loss:        ${profit:.2f} ({profit_pct:+.2f}%)")

    if profit > 0:
        print(f"\n✅ Strategy was PROFITABLE!")
    else:
        print(f"\n❌ Strategy had a LOSS")

    print("\n" + "="*70)
    print("  STRATEGY EXPLANATION")
    print("="*70)
    print("""
The Trend Following Strategy uses EMA (Exponential Moving Average) crossovers:

1. GOLDEN CROSS (BUY Signal):
   - When Fast EMA (20) crosses ABOVE Slow EMA (50)
   - Indicates upward momentum - price is trending UP
   - Strategy enters a LONG position (buys stock)

2. DEATH CROSS (SELL Signal):
   - When Fast EMA (20) crosses BELOW Slow EMA (50)
   - Indicates downward momentum - price is trending DOWN
   - Strategy exits position (sells stock)

3. RISK MANAGEMENT:
   - Stop Loss: Exits if price drops 2% below entry (limits losses)
   - Take Profit: Exits if price rises 4% above entry (locks in gains)

BEST FOR:
✅ Strong trending markets (up or down)
✅ Momentum-based moves
✅ Avoiding choppy/sideways markets

WORST FOR:
❌ Sideways/ranging markets (whipsaws)
❌ High volatility with no clear trend
❌ Markets with frequent reversals
    """)

    # Stop engine
    engine.stop()
    print("\nBacktest complete!")

if __name__ == "__main__":
    main()

