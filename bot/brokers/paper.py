import uuid
import logging
from collections import defaultdict
from core.base import Broker
from core.event import Event, EventType
from core.constants import Side, OrderType, Status

logger = logging.getLogger(__name__)

class PaperBroker(Broker):
    
    # ------------------------------------------------------------------
    # BLOCK 1: THE SETUP
    # We initialize our empty "Excel Sheets" to track money and orders.
    # ------------------------------------------------------------------
    def __init__(self, engine, initial_cash=100000.0):
        super().__init__(engine)
        
        self.cash = initial_cash
        
        # Dictionary to store how many shares we own: {'AAPL': 10}
        self.positions = {}
        
        # Dictionary to remember the last price we saw: {'AAPL': 150.20}
        self.last_prices = {}
        
        # The "Waiting Room" for Limit Orders.
        # Key is Symbol, Value is a simple list of orders.
        # Example: {'AAPL': [Order1, Order2]}
        self.open_orders = defaultdict(list)
        
        # Start listening to the market
        self.engine.register(EventType.TICK, self._on_tick)

    # ------------------------------------------------------------------
    # BLOCK 2: THE LISTENER
    # A new price arrived. Update memory and check the waiting room.
    # ------------------------------------------------------------------
    def _on_tick(self, event):
        symbol = event.data['symbol']
        price = event.data['price']
        
        # 1. Update our memory
        self.last_prices[symbol] = price
        
        # 2. Check if this new price triggers any pending orders
        if symbol in self.open_orders:
            self._check_pending_orders(symbol, price)

    # ------------------------------------------------------------------
    # BLOCK 3: THE ENTRY POINT
    # Strategy sent an order. Decide: Fill Now (Market) or Wait (Limit)?
    # ------------------------------------------------------------------
    def execute_order(self, order):
        # Give the order a unique ID so we can track it
        order.id = str(uuid.uuid4())[:8]
        
        # CASE A: Market Order -> Fill Immediately
        if order.order_type == OrderType.MARKET:
            # Look up the price from our memory
            current_price = self.last_prices.get(order.symbol)
            
            if current_price:
                self._fill_order(order, current_price)
            else:
                logger.warning(f"[Broker] REJECTED: No price known for {order.symbol}")

        # CASE B: Limit Order -> Add to Waiting Room
        elif order.order_type == OrderType.LIMIT:
            logger.info(f"[Broker] OPEN LIMIT: {order.direction} {order.symbol} @ {order.price}")
            
            # Store it in our list
            self.open_orders[order.symbol].append(order)
            
            # Tell the strategy we accepted it
            self._send_event(order, Status.OPEN, order.price)

    # ------------------------------------------------------------------
    # BLOCK 4: THE MATCHER
    # Loop through the waiting list and see if price criteria is met.
    # ------------------------------------------------------------------
    def _check_pending_orders(self, symbol, current_price):
        orders = self.open_orders[symbol]
        
        # We loop through a COPY of the list (orders[:]) 
        # because we might remove items from it while looping.
        for order in orders[:]:
            
            should_fill = False
            
            # Rule for Buying: Market Price is CHEAPER or EQUAL to Limit
            if order.direction == Side.BUY:
                if current_price <= order.price:
                    should_fill = True
            
            # Rule for Selling: Market Price is HIGHER or EQUAL to Limit
            elif order.direction == Side.SELL:
                if current_price >= order.price:
                    should_fill = True
            
            # If criteria met, Fill it and Remove from Waiting Room
            if should_fill:
                self._fill_order(order, current_price)
                orders.remove(order)

    # ------------------------------------------------------------------
    # BLOCK 5: THE ACCOUNTANT
    # Do the math. Update Cash. Update Positions. Send Receipt.
    # ------------------------------------------------------------------
    def _fill_order(self, order, fill_price):
        cost = fill_price * order.quantity
        
        # 1. Check Logic (Do we have funds?)
        if order.direction == Side.BUY:
            if self.cash >= cost:
                self.cash -= cost
                self.positions[order.symbol] = self.positions.get(order.symbol, 0) + order.quantity
                self._send_event(order, Status.FILLED, fill_price)
            else:
                logger.warning(f"[Broker] REJECTED: Not enough cash to buy {order.symbol}")
                
        elif order.direction == Side.SELL:
            current_qty = self.positions.get(order.symbol, 0)
            if current_qty >= order.quantity:
                self.cash += cost
                self.positions[order.symbol] = current_qty - order.quantity
                self._send_event(order, Status.FILLED, fill_price)
            else:
                logger.warning(f"[Broker] REJECTED: Not enough shares to sell {order.symbol}")

    # ------------------------------------------------------------------
    # Helper to clean up event sending
    # ------------------------------------------------------------------
    def _send_event(self, order, status, price):
        if status == Status.FILLED:
            logger.info(f"[Broker] *** FILLED {order.direction} {order.symbol} @ {price} ***")
            
        event_data = {
            'order_id': order.id,
            'symbol': order.symbol,
            'status': status,
            'price': price,
            'quantity': order.quantity,
            'direction': order.direction
        }
        self.engine.put(Event(EventType.ORDER, event_data))

    # Required by the Base Class
    def get_balance(self):
        return self.cash

    def get_positions(self):
        return self.positions

    def get_history(self, symbol, timeframe):
        return []