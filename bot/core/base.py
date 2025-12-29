import logging
from abc import ABC, abstractmethod
from core.event import Event, EventType
from core.engine import Engine
from core.models import OrderRequest

logger = logging.getLogger(__name__)

class Strategy(ABC):
    """
    Base class for all user strategies.
    Automates connection to the Engine and simplifies the API for the user.
    """
    def __init__(self, engine: 'Engine'):
        self.engine = engine
        self.active = False
        self.orders = {} # storage for order IDs if needed

    def start(self):
        """Register handlers and start listening."""
        self.active = True
        self.engine.register(EventType.TICK, self.on_tick)
        self.engine.register(EventType.ORDER, self.on_order)
        logger.info(f"Strategy {self.__class__.__name__} started")

    def stop(self):
        """Unregister handlers."""
        self.active = False
        self.engine.unregister(EventType.TICK, self.on_tick)
        self.engine.unregister(EventType.ORDER, self.on_order)

    def buy(self, symbol, quantity, price=None):
        """
        Helper method to send a Buy signal.
        """
        req = OrderRequest(
            symbol, 
            quantity, 
            'BUY', 
            'LIMIT' if price else 'MARKET', 
            price
        )
        # Wrap the request in an Event and push to the engine
        event = Event(EventType.SIGNAL, req)
        self.engine.put(event)

    def sell(self, symbol, quantity, price=None):
        """
        Helper method to send a Sell signal.
        """
        req = OrderRequest(
            symbol, 
            quantity, 
            'SELL', 
            'LIMIT' if price else 'MARKET', 
            price
        )
        event = Event(EventType.SIGNAL, req)
        self.engine.put(event)

    @abstractmethod
    def on_tick(self, event):
        """
        Core logic: Called on every market update.
        Must be implemented by the specific strategy.
        """
        pass

    @abstractmethod
    def on_order(self, event):
        """
        Core logic: Called when an order status changes (filled, rejected, etc).
        Must be implemented by the specific strategy.
        """
        pass


class Broker(ABC):
    """
    The Universal Translator.
    All specific broker implementations (Binance, Backtester, InteractiveBrokers) 
    must inherit from this class.
    """
    def __init__(self, engine: 'Engine'):
        self.engine = engine
        # Brokers automatically listen for SIGNAL events from strategies
        self.engine.register(EventType.SIGNAL, self.on_signal)

    def on_signal(self, event):
        """
        Listens for SIGNAL events from strategies and routes them to execution.
        """
        order_request = event.data
        logger.info(f"[Broker] Received Request: {order_request}")
        self.execute_order(order_request)

    @abstractmethod
    def execute_order(self, order_request):
        """
        Place the order on the actual exchange (or simulator).
        """
        pass

    @abstractmethod
    def get_balance(self):
        """
        Return the account balance (cash).
        """
        pass

    @abstractmethod
    def get_positions(self):
        """
        Return current open positions.
        """
        pass
    
    @abstractmethod
    def get_history(self, symbol, timeframe):
        """
        Fetch historical data.
        """
        pass