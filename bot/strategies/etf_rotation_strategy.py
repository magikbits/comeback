import logging
from collections import defaultdict
from core.base import Strategy
from core.event import EventType

logger = logging.getLogger(__name__)

class ETFRotationStrategy(Strategy):
    """
    ETF Rotation Strategy - Buy Low, Sell High with Trailing Profit
    
    Strategy Logic:
    1. Daily, calculate (CMP - DMA) / CMP * 100 for each ETF
    2. Sort ETFs by this percentage (most negative = most fallen)
    3. Buy the most fallen ETF (or 2nd/3rd if 1st is already held)
    4. Average down if existing position has >L% loss
    5. When profit > Y%, start trailing stop loss at 0.5% below CMP
    
    Parameters:
    - dma_period: 10 days (moving average period)
    - profit_threshold: 6.5% (start trailing profit)
    - trailing_stop: 0.5% (trailing stop loss)
    - loss_threshold: 4% (average down threshold)
    - max_positions: 40 (networth / 40 per position)
    - max_fallen_check: 3 (check top 3 fallen ETFs)
    
    Position Sizing:
    - Investment per trade = Networth / 40
    - Networth = Capital + Current Portfolio Value
    
    Exit Strategy:
    - Trailing stop loss triggered (0.5% below peak after 6.5% profit)
    """
    
    def __init__(self, engine, broker=None):
        super().__init__(engine)
        self.broker = broker
        
        # Strategy Parameters
        self.dma_period = 10  # 10-day moving average
        self.profit_threshold = 0.065  # 6.5% profit to start trailing
        self.trailing_stop_pct = 0.005  # 0.5% trailing stop
        self.loss_threshold = 0.03  # 3% loss to average down (lowered from 4%)
        self.stop_loss_threshold = 0.10  # 10% stop loss - exit if loss exceeds this
        self.max_positions = 40  # Divide networth by 40
        self.max_concurrent_positions = 10  # Maximum number of positions to hold at once
        self.cash_reserve_pct = 0.20  # Keep 20% cash reserve
        self.max_fallen_check = 3  # Check top 3 fallen ETFs
        
        # State Variables
        self.price_history = defaultdict(list)  # symbol -> [prices]
        self.positions = {}  # symbol -> {'quantity': int, 'entry_price': float, 'peak_price': float, 'trailing': bool, 'average_down_count': int}
        self.daily_trade_done = False  # Only 1 buy per day
        self.tick_count = 0
        self.last_trade_day = None
        self.max_average_down = 3  # Maximum number of times to average down per position
        
        logger.info(f"ETFRotationStrategy initialized: DMA={self.dma_period}, "
                   f"Profit Threshold={self.profit_threshold*100}%, "
                   f"Trailing Stop={self.trailing_stop_pct*100}%, "
                   f"Loss Threshold={self.loss_threshold*100}%, "
                   f"Stop Loss={self.stop_loss_threshold*100}%, "
                   f"Max Concurrent Positions={self.max_concurrent_positions}, "
                   f"Cash Reserve={self.cash_reserve_pct*100}%")

    def start(self):
        """Register handlers and start listening - includes BAR events for daily candles"""
        super().start()  # Register TICK and ORDER events
        self.engine.register(EventType.BAR, self.on_bar)  # Also register for BAR events
        logger.info(f"ETFRotationStrategy registered for BAR events")

    def on_tick(self, event):
        """Process each tick - update price history and check for trades"""
        price = event.data['price']
        symbol = event.data['symbol']
        timestamp = event.data.get('timestamp')
        
        self.tick_count += 1
        
        # Update price history
        self.price_history[symbol].append(price)
        
        # Keep only last DMA_period + 1 prices
        if len(self.price_history[symbol]) > self.dma_period + 1:
            self.price_history[symbol].pop(0)
        
        # Check if new day (reset daily trade flag)
        if timestamp:
            current_day = timestamp.date() if hasattr(timestamp, 'date') else None
            if current_day and current_day != self.last_trade_day:
                self.daily_trade_done = False
                self.last_trade_day = current_day
        
        # Update positions (check exit conditions)
        if symbol in self.positions:
            self._check_exit_conditions(symbol, price)
        
        # Log every 100 ticks
        if self.tick_count % 100 == 0:
            logger.info(f"[ETF] Processed {self.tick_count} ticks | Positions: {len(self.positions)} | "
                       f"Price History: {len(self.price_history)} symbols")
    
    def on_bar(self, event):
        """
        Process end-of-day bar - this is where we make buy decisions
        Called once per day per symbol
        """
        symbol = event.data.get('symbol')
        timestamp = event.data.get('timestamp')
        close_price = event.data.get('close')

        logger.info(f"[ETF] on_bar() called for {symbol} at {timestamp}")

        # Update price history with close price
        if close_price:
            self.price_history[symbol].append(close_price)
            # Keep only last DMA_period + 1 prices
            if len(self.price_history[symbol]) > self.dma_period + 1:
                self.price_history[symbol].pop(0)

        # Check exit conditions for existing positions (stop-loss, trailing stop, etc.)
        if symbol in self.positions and close_price:
            self._check_exit_conditions(symbol, close_price)
            # If position was closed, it won't be in positions anymore
            if symbol not in self.positions:
                return  # Position closed, skip buy logic

        # Check if new day (reset daily trade flag)
        if timestamp:
            current_day = timestamp.date() if hasattr(timestamp, 'date') else timestamp
            if isinstance(current_day, (int, float)):
                # Convert Unix timestamp to date
                from datetime import datetime
                current_day = datetime.fromtimestamp(current_day).date()

            if current_day != self.last_trade_day:
                self.daily_trade_done = False
                self.last_trade_day = current_day
                logger.info(f"[ETF] New trading day: {current_day}")

        # Skip if we already made a trade today
        if self.daily_trade_done:
            return
        
        # Calculate indicators for all symbols
        fallen_etfs = self._calculate_fallen_etfs()
        
        if not fallen_etfs:
            logger.info("[ETF] No ETFs with sufficient price history for DMA calculation")
            return
        
        # Log top 3 fallen ETFs
        logger.info(f"[ETF] Top 3 Fallen ETFs: {fallen_etfs[:3]}")
        
        # Check top 3 fallen ETFs for buy opportunity
        for symbol, fall_pct in fallen_etfs[:self.max_fallen_check]:
            if self._should_buy(symbol, fall_pct):
                self._execute_buy(symbol, fall_pct)
                self.daily_trade_done = True
                break
        
        if not self.daily_trade_done:
            logger.info("[ETF] No buy opportunity found in top 3 fallen ETFs")

    def on_order(self, event):
        """Update positions when orders are filled"""
        if event.data['status'] == 'FILLED':
            symbol = event.data['symbol']
            direction = event.data['direction']
            quantity = event.data['quantity']
            price = event.data['price']

            if direction == 'BUY':
                if symbol in self.positions:
                    # Average down
                    old_qty = self.positions[symbol]['quantity']
                    old_price = self.positions[symbol]['entry_price']
                    new_qty = old_qty + quantity
                    new_avg_price = ((old_qty * old_price) + (quantity * price)) / new_qty

                    self.positions[symbol]['quantity'] = new_qty
                    self.positions[symbol]['entry_price'] = new_avg_price
                    self.positions[symbol]['peak_price'] = max(self.positions[symbol]['peak_price'], price)
                    self.positions[symbol]['average_down_count'] += 1  # Increment counter

                    logger.info(f"[ETF] ✅ AVERAGED DOWN: {symbol} | New Qty: {new_qty} | "
                               f"New Avg Price: ₹{new_avg_price:.2f} | Current: ₹{price:.2f} | "
                               f"Average Down Count: {self.positions[symbol]['average_down_count']}/{self.max_average_down}")
                else:
                    # New position
                    self.positions[symbol] = {
                        'quantity': quantity,
                        'entry_price': price,
                        'peak_price': price,
                        'trailing': False,
                        'average_down_count': 0  # Initialize counter
                    }
                    logger.info(f"[ETF] ✅ POSITION OPENED: {symbol} | Qty: {quantity} | Price: ₹{price:.2f}")

            elif direction == 'SELL':
                if symbol in self.positions:
                    entry_price = self.positions[symbol]['entry_price']
                    pnl = (price - entry_price) * quantity
                    pnl_pct = ((price - entry_price) / entry_price) * 100

                    logger.info(f"[ETF] ✅ POSITION CLOSED: {symbol} | Qty: {quantity} | "
                               f"Entry: ₹{entry_price:.2f} | Exit: ₹{price:.2f} | "
                               f"P&L: ₹{pnl:.2f} ({pnl_pct:+.2f}%)")

                    del self.positions[symbol]

    # ------------------------------------------------------------------
    # HELPER METHODS
    # ------------------------------------------------------------------

    def _calculate_fallen_etfs(self):
        """
        Calculate (CMP - DMA) / CMP * 100 for all ETFs
        Returns: List of (symbol, fall_pct) sorted by fall_pct (most negative first)
        """
        fallen_list = []

        for symbol, prices in self.price_history.items():
            if len(prices) < self.dma_period:
                continue  # Not enough data

            cmp = prices[-1]  # Current market price
            dma = sum(prices[-self.dma_period:]) / self.dma_period  # 10-day moving average

            fall_pct = ((cmp - dma) / cmp) * 100
            fallen_list.append((symbol, fall_pct))

        # Sort by fall_pct (most negative first)
        fallen_list.sort(key=lambda x: x[1])

        return fallen_list

    def _should_buy(self, symbol, fall_pct):
        """
        Check if we should buy this ETF
        Returns: True if buy conditions are met
        """
        # If not in portfolio, check if we can add new position
        if symbol not in self.positions:
            # Check if we've reached max concurrent positions
            if len(self.positions) >= self.max_concurrent_positions:
                logger.info(f"[ETF] ⏭️  Max concurrent positions ({self.max_concurrent_positions}) reached - SKIP {symbol}")
                return False
            logger.info(f"[ETF] 🎯 {symbol} is most fallen ({fall_pct:.2f}%) - NEW BUY")
            return True

        # If in portfolio, check if loss > L% (average down)
        current_price = self.price_history[symbol][-1]
        entry_price = self.positions[symbol]['entry_price']
        current_loss_pct = ((current_price - entry_price) / entry_price)
        average_down_count = self.positions[symbol].get('average_down_count', 0)

        # Check if we've exceeded max average down attempts
        if average_down_count >= self.max_average_down:
            logger.warning(f"[ETF] ⚠️  {symbol} reached max average down limit ({average_down_count}/{self.max_average_down}) - "
                          f"Current loss: {current_loss_pct*100:.2f}% - SKIP")
            return False

        if current_loss_pct < -self.loss_threshold:
            logger.info(f"[ETF] 📉 {symbol} has {current_loss_pct*100:.2f}% loss - AVERAGE DOWN "
                       f"({average_down_count + 1}/{self.max_average_down})")
            return True
        else:
            logger.info(f"[ETF] ⏭️  {symbol} already held with {current_loss_pct*100:.2f}% loss - SKIP")
            return False

    def _execute_buy(self, symbol, fall_pct):
        """Execute buy order with position sizing"""
        if not self.broker:
            logger.warning("[ETF] No broker available - cannot execute buy")
            return

        try:
            # Get available cash
            available_cash = self.broker.get_balance()

            # Calculate usable cash (keep cash reserve)
            portfolio_value = self._calculate_portfolio_value()
            total_capital = available_cash + portfolio_value
            cash_reserve = total_capital * self.cash_reserve_pct
            usable_cash = available_cash - cash_reserve

            # Check if we have enough cash
            if usable_cash <= 0:
                logger.warning(f"[ETF] ⚠️  No usable cash available (Cash: ₹{available_cash:,.2f}, Reserve: ₹{cash_reserve:,.2f})")
                return

            # Position size = Total Capital / 40 (but limited by usable cash)
            target_position_size = total_capital / self.max_positions
            position_size = min(target_position_size, usable_cash)

            # Get current price
            current_price = self.price_history[symbol][-1]

            # Calculate quantity
            quantity = int(position_size / current_price)

            if quantity < 1:
                logger.warning(f"[ETF] ⚠️  Position size too small for {symbol} (₹{position_size:.2f} / ₹{current_price:.2f})")
                return

            actual_cost = quantity * current_price

            # Final check: ensure we have enough cash
            if actual_cost > usable_cash:
                logger.warning(f"[ETF] ⚠️  Not enough cash for {symbol} (Need: ₹{actual_cost:,.2f}, Have: ₹{usable_cash:,.2f})")
                return

            logger.info(f"[ETF] 📈 BUY ORDER: {symbol} | Qty: {quantity} | Price: ₹{current_price:.2f} | "
                       f"Cost: ₹{actual_cost:,.2f} | Fall: {fall_pct:.2f}% | "
                       f"Cash: ₹{available_cash:,.2f} | Usable: ₹{usable_cash:,.2f}")

            self.buy(symbol, quantity)

        except Exception as e:
            logger.error(f"[ETF] ❌ Failed to execute buy for {symbol}: {e}")

    # ============================================================================
    # EXIT LOGIC - Position Management & Risk Control
    # ============================================================================

    def _check_exit_conditions(self, symbol, current_price):
        """
        Main exit logic orchestrator - checks all exit conditions in priority order

        Exit Priority:
        1. Forced exit (maxed out averaging down)
        2. Stop-loss (loss exceeds threshold)
        3. Trailing stop (profit protection)
        """
        if symbol not in self.positions:
            return

        position = self.positions[symbol]
        entry_price = position['entry_price']
        profit_pct = ((current_price - entry_price) / entry_price)
        average_down_count = position.get('average_down_count', 0)

        # Priority 1: Forced exit after max averaging down
        if self._should_force_exit(profit_pct, average_down_count):
            self._exit_position(symbol, current_price, "FORCED EXIT", profit_pct, average_down_count)
            return

        # Priority 2: Stop-loss protection
        if self._should_stop_loss(profit_pct):
            self._exit_position(symbol, current_price, "STOP LOSS", profit_pct)
            return

        # Priority 3: Trailing stop management
        self._manage_trailing_stop(symbol, current_price, entry_price, profit_pct)

    def _should_force_exit(self, profit_pct, average_down_count):
        """Check if position should be force-exited after max averaging down"""
        return average_down_count >= self.max_average_down and profit_pct < -0.05

    def _should_stop_loss(self, profit_pct):
        """Check if stop-loss threshold is hit"""
        return profit_pct < -self.stop_loss_threshold

    def _exit_position(self, symbol, current_price, reason, profit_pct, average_down_count=None):
        """Execute position exit with logging"""
        position = self.positions[symbol]
        entry_price = position['entry_price']

        if reason == "FORCED EXIT":
            logger.warning(f"[ETF] 🛑 FORCED EXIT (Max Average Down): {symbol} | "
                          f"Loss: {profit_pct*100:.2f}% | Average Down: {average_down_count}/{self.max_average_down} | "
                          f"Entry: ₹{entry_price:.2f} | Current: ₹{current_price:.2f}")
        elif reason == "STOP LOSS":
            logger.warning(f"[ETF] 🛑 STOP LOSS HIT: {symbol} | "
                          f"Loss: {profit_pct*100:.2f}% | "
                          f"Entry: ₹{entry_price:.2f} | Current: ₹{current_price:.2f}")
        elif reason == "TRAILING STOP":
            peak_price = position['peak_price']
            stop_price = peak_price * (1 - self.trailing_stop_pct)
            drop_from_peak = ((current_price - peak_price) / peak_price) * 100
            logger.warning(f"[ETF] 🛑 TRAILING STOP HIT: {symbol} | "
                          f"Current: ₹{current_price:.2f} | Peak: ₹{peak_price:.2f} | "
                          f"Stop: ₹{stop_price:.2f} | Drop: {drop_from_peak:.2f}%")

        self.sell(symbol, position['quantity'])

    def _manage_trailing_stop(self, symbol, current_price, entry_price, profit_pct):
        """Manage trailing stop - start trailing or check trailing stop exit"""
        position = self.positions[symbol]
        peak_price = position['peak_price']
        trailing = position['trailing']

        # Start trailing if profit threshold reached
        if not trailing and profit_pct >= self.profit_threshold:
            position['trailing'] = True
            position['peak_price'] = current_price
            logger.info(f"[ETF] 🎯 TRAILING STARTED: {symbol} | Profit: {profit_pct*100:.2f}% | "
                       f"Entry: ₹{entry_price:.2f} | Current: ₹{current_price:.2f}")
            return

        # If trailing is active, update peak and check exit
        if trailing:
            # Update peak price if new high
            if current_price > peak_price:
                position['peak_price'] = current_price
                logger.info(f"[ETF] 📈 NEW PEAK: {symbol} | Peak: ₹{current_price:.2f} | "
                           f"Profit: {profit_pct*100:.2f}%")

            # Check if trailing stop is hit
            stop_price = peak_price * (1 - self.trailing_stop_pct)
            if current_price <= stop_price:
                self._exit_position(symbol, current_price, "TRAILING STOP", profit_pct)

    def _calculate_portfolio_value(self):
        """Calculate current value of all positions"""
        total_value = 0.0

        for symbol, position in self.positions.items():
            if symbol in self.price_history and self.price_history[symbol]:
                current_price = self.price_history[symbol][-1]
                quantity = position['quantity']
                total_value += current_price * quantity

        return total_value

