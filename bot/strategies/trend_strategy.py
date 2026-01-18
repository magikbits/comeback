import logging
from core.base import Strategy

logger = logging.getLogger(__name__)

class TrendFollowingStrategy(Strategy):
    """
    A Trend Following strategy using EMA Crossover with Risk Management.

    Logic:
    1. Calculate Fast EMA (Short-term trend) and Slow EMA (Long-term trend).
    2. BUY when Fast EMA crosses ABOVE Slow EMA (Golden Cross) with confirmation.
    3. SELL when Fast EMA crosses BELOW Slow EMA (Death Cross) with confirmation.
    4. Safety: Strict Stop Loss (2%) and Take Profit (4%).
    5. Noise Filter: Minimum gap required to confirm crossover (avoid whipsaw).

    Parameters:
    - short_window: 20 (Fast EMA - reacts quickly to price changes)
    - long_window: 50 (Slow EMA - shows overall trend)
    - stop_loss_pct: 2% (Exit if price drops 2% below entry)
    - take_profit_pct: 4% (Exit if price rises 4% above entry)
    - min_crossover_gap: 0.1% (Minimum gap to confirm crossover - reduces false signals)

    Improvements:
    - Detects actual crossover (not just current state)
    - Requires minimum gap to avoid noise/whipsaw
    - Prioritizes stop loss/take profit over trend reversal
    """
    def __init__(self, engine, broker=None):
        super().__init__(engine)
        self.broker = broker  # Store broker reference for position sizing

        # Strategy Parameters
        self.short_window = 20  # Fast Moving Average (Sensitivity)
        self.long_window = 50   # Slow Moving Average (Baseline)
        self.stop_loss_pct = 0.02  # 2% stop loss
        self.take_profit_pct = 0.04  # 4% take profit
        self.position_size_pct = 0.25  # Use 25% of available cash per trade
        self.min_crossover_gap = 0.001  # Minimum 0.1% gap to confirm crossover (avoid noise)

        # State Variables
        self.ema_short = None
        self.ema_long = None
        self.entry_price = None
        self.holdings = 0
        self.tick_count = 0
        self.prev_ema_short = None
        self.prev_ema_long = None

        logger.info(f"TrendFollowingStrategy initialized: EMA({self.short_window}/{self.long_window}), "
                   f"SL={self.stop_loss_pct*100}%, TP={self.take_profit_pct*100}%, "
                   f"Position Size={self.position_size_pct*100}%, Min Gap={self.min_crossover_gap*100}%")

    def on_tick(self, event):
        price = event.data['price']
        symbol = event.data['symbol']
        self.tick_count += 1

        # 1. Update Indicators
        self._update_indicators(price)

        # We need at least a few ticks to stabilize the EMA before trading
        if self.ema_short is None or self.ema_long is None:
            return

        # Log every 10 ticks to show indicator values
        if self.tick_count % 10 == 0:
            logger.info(f"[Trend] Price: ${price:.2f} | EMA-{self.short_window}: ${self.ema_short:.2f} | "
                       f"EMA-{self.long_window}: ${self.ema_long:.2f} | Holdings: {self.holdings}")

        # 2. Risk Management (If we have a position)
        if self.holdings > 0:
            if self._check_exit_conditions(symbol, price):
                return # If we sold, stop processing

        # 3. Entry Logic (Crossover with confirmation)
        # Only trade if we have previous values to detect actual crossover
        if self.prev_ema_short is not None and self.prev_ema_long is not None:
            # Calculate gap percentage to avoid noise
            gap_pct = abs(self.ema_short - self.ema_long) / self.ema_long

            # BULLISH CROSSOVER: Fast EMA crosses ABOVE Slow EMA
            if (self.prev_ema_short <= self.prev_ema_long and
                self.ema_short > self.ema_long and
                gap_pct >= self.min_crossover_gap):

                if self.holdings == 0:
                    logger.info(f"[Trend] 🟢 GOLDEN CROSS! EMA-{self.short_window} (${self.ema_short:.2f}) > "
                               f"EMA-{self.long_window} (${self.ema_long:.2f}) - Gap: {gap_pct*100:.2f}% - BULLISH SIGNAL")
                    self._enter_position(symbol, price)

            # BEARISH CROSSOVER: Fast EMA crosses BELOW Slow EMA
            elif (self.prev_ema_short >= self.prev_ema_long and
                  self.ema_short < self.ema_long and
                  gap_pct >= self.min_crossover_gap):

                if self.holdings > 0:
                    logger.info(f"[Trend] 🔴 DEATH CROSS! EMA-{self.short_window} (${self.ema_short:.2f}) < "
                               f"EMA-{self.long_window} (${self.ema_long:.2f}) - Gap: {gap_pct*100:.2f}% - BEARISH SIGNAL")
                    self._exit_position(symbol, price, reason="Trend Reversal")

        # Store current values for next tick
        self.prev_ema_short = self.ema_short
        self.prev_ema_long = self.ema_long

    def on_order(self, event):
        """
        Update our local position state when an order fills.
        """
        if event.data['status'] == 'FILLED':
            direction = event.data['direction']
            quantity = event.data['quantity']
            price = event.data['price']

            if direction == 'BUY':
                self.holdings += quantity
                self.entry_price = price
                logger.info(f"[Trend] ✅ POSITION OPENED: {self.holdings} shares @ ${price:.2f} "
                           f"(Stop: ${price * (1 - self.stop_loss_pct):.2f}, "
                           f"Target: ${price * (1 + self.take_profit_pct):.2f})")

            elif direction == 'SELL':
                pnl = None
                if self.entry_price:
                    pnl = (price - self.entry_price) * quantity
                    pnl_pct = ((price - self.entry_price) / self.entry_price) * 100
                    logger.info(f"[Trend] ✅ POSITION CLOSED: Sold {quantity} shares @ ${price:.2f} "
                               f"(Entry: ${self.entry_price:.2f}, P&L: ${pnl:.2f} / {pnl_pct:+.2f}%)")
                else:
                    logger.info(f"[Trend] ✅ POSITION CLOSED: Sold {quantity} shares @ ${price:.2f}")

                self.holdings -= quantity
                self.entry_price = None

    # ------------------------------------------------------------------
    # HELPER METHODS
    # ------------------------------------------------------------------

    def _update_indicators(self, price):
        """
        Iterative EMA Calculation:
        EMA_today = (Price * k) + (EMA_yesterday * (1-k))
        """
        # Calculate multipliers (k)
        k_short = 2 / (self.short_window + 1)
        k_long = 2 / (self.long_window + 1)
        
        # Initialize if first tick
        if self.ema_short is None:
            self.ema_short = price
            self.ema_long = price
        else:
            self.ema_short = (price * k_short) + (self.ema_short * (1 - k_short))
            self.ema_long = (price * k_long) + (self.ema_long * (1 - k_long))

    def _check_exit_conditions(self, symbol, current_price):
        """
        Checks Stop Loss and Take Profit. Returns True if a sale occurred.
        """
        if self.entry_price is None:
            return False

        # Stop Loss
        stop_price = self.entry_price * (1 - self.stop_loss_pct)
        if current_price <= stop_price:
            loss_pct = ((current_price - self.entry_price) / self.entry_price) * 100
            logger.warning(f"[Trend] 🛑 STOP LOSS TRIGGERED! Price ${current_price:.2f} <= ${stop_price:.2f} "
                          f"({loss_pct:.2f}%)")
            self._exit_position(symbol, current_price, reason="Stop Loss")
            return True

        # Take Profit
        take_profit_price = self.entry_price * (1 + self.take_profit_pct)
        if current_price >= take_profit_price:
            profit_pct = ((current_price - self.entry_price) / self.entry_price) * 100
            logger.info(f"[Trend] 🎯 TAKE PROFIT TRIGGERED! Price ${current_price:.2f} >= ${take_profit_price:.2f} "
                       f"({profit_pct:.2f}%)")
            self._exit_position(symbol, current_price, reason="Take Profit")
            return True

        return False

    def _enter_position(self, symbol, price):
        """
        Send Buy Order with dynamic position sizing based on available cash.
        """
        # Dynamic position sizing if broker is available
        if self.broker:
            try:
                # Get available cash from broker
                available_cash = self.broker.get_balance()

                # First check if we can afford at least 1 unit
                if available_cash < price:
                    logger.warning(f"[Trend] ⚠️ Insufficient funds to enter position. "
                                  f"Available: ₹{available_cash:.2f}, Required: ₹{price:.2f}")
                    return

                # Calculate position size (use configured percentage of available cash)
                position_value = available_cash * self.position_size_pct

                # Calculate quantity (round down to avoid insufficient funds)
                quantity = int(position_value / price)

                # Ensure at least 1 unit if we have enough cash
                if quantity < 1:
                    quantity = 1

                # Calculate actual cost
                actual_cost = quantity * price

                logger.info(f"[Trend] 📈 Placing BUY order for {quantity} {symbol} @ ₹{price:.2f} "
                           f"(Cost: ₹{actual_cost:,.2f}, Available: ₹{available_cash:,.2f}, "
                           f"Using: {(actual_cost/available_cash)*100:.1f}%)")
            except Exception as e:
                logger.warning(f"[Trend] ⚠️ Failed to get balance from broker: {e}. Using fixed quantity.")
                quantity = 1  # Fallback to 1 unit
        else:
            # Fallback to fixed quantity if broker not available
            quantity = 1
            logger.info(f"[Trend] 📈 Placing BUY order for {quantity} {symbol} @ ₹{price:.2f} (Fixed quantity)")

        # We use a MARKET order for immediate entry to catch the trend
        self.buy(symbol, quantity)

    def _exit_position(self, symbol, price, reason):
        """
        Send Sell Order.
        """
        logger.warning(f"[Trend] ⚠️ Exiting Position: {reason} @ ${price:.2f}")
        self.sell(symbol, self.holdings)