import logging
from core.base import Strategy

logger = logging.getLogger(__name__)

class TestStrategy(Strategy):
    """
    A simple Mean Reversion strategy for testing.
    It buys when the price is low and sells when it's high.
    """
    def on_tick(self, event):
        price = event.data['price']
        symbol = event.data['symbol']

        # Log every tick
        logger.info(f"[Strategy] Tick received: {symbol} @ ${price}")

        # Simple Logic:
        # 1. If Price < 98.00, we think it's cheap. Buy 10 shares at $97.50 (Limit).
        if price < 98.00:
            target_price = 97.50
            logger.info(f"[Strategy] Price {price} is cheap! Placing LIMIT BUY at {target_price}")
            self.buy(symbol, 10, price=target_price)

        # 2. If Price > 99.50, we think it's expensive. Sell 10 shares at $100.00 (Limit).
        # Changed from 102.00 to 99.50 to make sells happen more frequently
        elif price > 99.50:
            target_price = 100.00
            logger.info(f"[Strategy] Price {price} is expensive! Placing LIMIT SELL at {target_price}")
            self.sell(symbol, 10, price=target_price)

    def on_order(self, event):
        """
        Callback when an order status changes.
        """
        status = event.data['status']
        direction = event.data['direction']
        symbol = event.data['symbol']

        if status == "FILLED":
            fill_price = event.data['price']
            logger.info(f"[Strategy] 🍾 TRADE SUCCESS: {direction} {symbol} @ {fill_price}")