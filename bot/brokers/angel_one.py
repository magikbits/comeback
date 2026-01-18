"""
Angel One Broker Implementation

Live broker integration with Angel One SmartAPI.
Handles order execution, position tracking, and account management.
"""

import logging
import time
import pyotp
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from SmartApi import SmartConnect
from core.base import Broker
from core.event import Event, EventType
from core.constants import Status
from config.angel_one_config import AngelOneConfig
from utils.symbol_mapper import SymbolMapper

logger = logging.getLogger(__name__)


class AngelOneBroker(Broker):
    """
    Angel One live broker implementation.
    
    Connects to Angel One SmartAPI for live trading on NSE/BSE.
    """
    
    def __init__(self, engine, config: Optional[AngelOneConfig] = None,
                 enable_trading: bool = True):
        """
        Initialize Angel One broker.

        Args:
            engine: Event engine instance
            config: Angel One configuration (if None, loads from env)
            enable_trading: If True, register to handle ORDER events.
                            If False, only use for data fetching
        """
        if enable_trading:
            super().__init__(engine)
        else:
            # Don't register for ORDER events - just store engine reference
            self.engine = engine
        
        # Load config
        self.config = config or AngelOneConfig.from_env()
        if not self.config.validate():
            raise ValueError("Invalid Angel One configuration")
        
        # Initialize SmartAPI
        self.smart_api = SmartConnect(api_key=self.config.api_key)
        self.symbol_mapper = SymbolMapper()
        
        # Session state
        self.session_token: Optional[str] = None
        self.feed_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.is_authenticated = False
        
        # Order tracking
        self.pending_orders: Dict[str, dict] = {}  # order_id -> order_data
        self.positions: Dict[str, int] = {}  # symbol -> quantity
        self.cash: float = 0.0
        
        # Authenticate on initialization
        self._authenticate()
        
        logger.info(f"[AngelOne] Broker initialized for client {self.config.client_code}")
    
    def _authenticate(self) -> None:
        """Authenticate with Angel One using TOTP."""
        try:
            # Generate TOTP token
            totp = pyotp.TOTP(self.config.totp_secret)
            totp_token = totp.now()
            
            logger.info("[AngelOne] Authenticating...")
            
            # Generate session
            session_data = self.smart_api.generateSession(
                self.config.client_code,
                self.config.password,
                totp_token
            )
            
            if not session_data:
                raise Exception("Authentication failed: No response")

            if not session_data.get('status'):
                error_msg = session_data.get('message') or 'Unknown error'
                raise Exception(f"Authentication failed: {error_msg}")
            
            # Store session tokens
            data = session_data.get('data', {})
            self.session_token = data.get('jwtToken')
            self.feed_token = data.get('feedToken')
            self.refresh_token = data.get('refreshToken')
            self.is_authenticated = True
            
            logger.info("[AngelOne] ✅ Authentication successful")
            
            # Fetch initial account info
            self._update_account_info()
            
        except Exception as e:
            logger.error(f"[AngelOne] ❌ Authentication failed: {e}")
            raise
    
    def _update_account_info(self) -> None:
        """Fetch and update account balance and positions."""
        try:
            # Get funds
            funds_response = self.smart_api.rmsLimit()
            if funds_response and funds_response.get('status'):
                data = funds_response.get('data', {})
                self.cash = float(data.get('availablecash', 0.0))
                logger.info(f"[AngelOne] Available cash: ₹{self.cash:,.2f}")
            
            # Get positions
            positions_response = self.smart_api.position()
            if positions_response and positions_response.get('status'):
                data = positions_response.get('data', [])
                self.positions = {}
                for pos in data:
                    symbol = pos.get('tradingsymbol', '')
                    quantity = int(pos.get('netqty', 0))
                    if quantity != 0:
                        self.positions[symbol] = quantity
                
                if self.positions:
                    logger.info(f"[AngelOne] Current positions: {self.positions}")
                    
        except Exception as e:
            logger.warning(f"[AngelOne] Failed to update account info: {e}")
    
    def execute_order(self, order_request) -> None:
        """
        Execute an order on Angel One.
        
        Args:
            order_request: OrderRequest object from strategy
        """
        try:
            symbol = order_request.symbol
            quantity = order_request.quantity
            direction = order_request.direction  # 'BUY' or 'SELL'
            order_type = order_request.order_type  # 'MARKET' or 'LIMIT'
            price = order_request.price
            
            # Get token and exchange
            token, exchange, trading_symbol = self.symbol_mapper.get_token(symbol)
            
            logger.info(
                f"[AngelOne] 📤 Placing {direction} order: "
                f"{quantity} {symbol} @ {order_type}"
            )

            # Prepare order parameters
            order_params = {
                "variety": "NORMAL",
                "tradingsymbol": trading_symbol,
                "symboltoken": token,
                "transactiontype": direction,  # BUY or SELL
                "exchange": exchange,
                "ordertype": order_type,  # MARKET or LIMIT
                "producttype": "INTRADAY",  # INTRADAY or DELIVERY
                "duration": "DAY",
                "quantity": str(quantity)
            }

            # Add price for LIMIT orders
            if order_type == "LIMIT" and price:
                order_params["price"] = str(price)

            # Place order
            response = self.smart_api.placeOrder(order_params)

            if not response or response.get('status') == False:
                error_msg = response.get('message', 'Unknown error') if response else 'No response'
                logger.error(f"[AngelOne] ❌ Order failed: {error_msg}")

                # Send ORDER event with REJECTED status
                self._send_order_event(
                    order_id=None,
                    symbol=symbol,
                    status=Status.REJECTED,
                    price=price or 0.0,
                    quantity=quantity,
                    direction=direction,
                    message=error_msg
                )
                return

            # Order placed successfully
            data = response.get('data', {})
            order_id = data.get('orderid')

            logger.info(f"[AngelOne] ✅ Order placed: ID={order_id}")

            # Track pending order
            self.pending_orders[order_id] = {
                'symbol': symbol,
                'quantity': quantity,
                'direction': direction,
                'order_type': order_type,
                'price': price,
                'timestamp': time.time()
            }

            # Send ORDER event with PENDING status
            self._send_order_event(
                order_id=order_id,
                symbol=symbol,
                status=Status.PENDING,
                price=price or 0.0,
                quantity=quantity,
                direction=direction
            )

            # For MARKET orders, check status immediately
            if order_type == "MARKET":
                time.sleep(1)  # Wait a bit for order to fill
                self._check_order_status(order_id)

        except Exception as e:
            logger.error(f"[AngelOne] ❌ Order execution failed: {e}")
            self._send_order_event(
                order_id=None,
                symbol=order_request.symbol,
                status=Status.REJECTED,
                price=0.0,
                quantity=order_request.quantity,
                direction=order_request.direction,
                message=str(e)
            )

    def _check_order_status(self, order_id: str) -> None:
        """
        Check status of a pending order.

        Args:
            order_id: Angel One order ID
        """
        try:
            # Get order book
            response = self.smart_api.orderBook()

            if not response or response.get('status') == False:
                logger.warning(f"[AngelOne] Failed to fetch order book")
                return

            # Find our order
            orders = response.get('data', [])
            for order in orders:
                if order.get('orderid') == order_id:
                    status = order.get('status', '').upper()
                    avg_price = float(order.get('averageprice', 0.0))
                    filled_qty = int(order.get('filledshares', 0))

                    # Get order details from tracking
                    order_data = self.pending_orders.get(order_id, {})
                    symbol = order_data.get('symbol', '')
                    direction = order_data.get('direction', '')

                    # Check if order is filled
                    if status == 'COMPLETE':
                        logger.info(
                            f"[AngelOne] ✅ Order FILLED: {direction} {filled_qty} {symbol} @ ₹{avg_price}"
                        )

                        # Update positions
                        if direction == 'BUY':
                            self.positions[symbol] = self.positions.get(symbol, 0) + filled_qty
                        else:  # SELL
                            self.positions[symbol] = self.positions.get(symbol, 0) - filled_qty

                        # Send FILLED event
                        self._send_order_event(
                            order_id=order_id,
                            symbol=symbol,
                            status=Status.FILLED,
                            price=avg_price,
                            quantity=filled_qty,
                            direction=direction
                        )

                        # Remove from pending
                        self.pending_orders.pop(order_id, None)

                    elif status in ['REJECTED', 'CANCELLED']:
                        logger.warning(f"[AngelOne] ❌ Order {status}: {order_id}")

                        # Send REJECTED event
                        self._send_order_event(
                            order_id=order_id,
                            symbol=symbol,
                            status=Status.REJECTED,
                            price=0.0,
                            quantity=order_data.get('quantity', 0),
                            direction=direction
                        )

                        # Remove from pending
                        self.pending_orders.pop(order_id, None)

                    break

        except Exception as e:
            logger.error(f"[AngelOne] Failed to check order status: {e}")

    def _send_order_event(self, order_id: Optional[str], symbol: str, status: str,
                          price: float, quantity: int, direction: str,
                          message: str = "") -> None:
        """Send ORDER event to engine."""
        event_data = {
            'order_id': order_id or 'unknown',
            'symbol': symbol,
            'status': status,
            'price': price,
            'quantity': quantity,
            'direction': direction,
            'message': message
        }
        self.engine.put(Event(EventType.ORDER, event_data))

    # Required by Broker base class
    def get_balance(self) -> float:
        """Get available cash balance."""
        self._update_account_info()
        return self.cash

    def get_positions(self) -> Dict[str, int]:
        """Get current positions."""
        self._update_account_info()
        return self.positions.copy()

    def get_history(self, symbol: str, timeframe: str = "ONE_MINUTE",
                    from_date: str = None, to_date: str = None) -> List[dict]:
        """
        Fetch historical candle data from Angel One.

        Args:
            symbol: Symbol to fetch (e.g., "NIFTY", "RELIANCE")
            timeframe: Candle interval - ONE_MINUTE, THREE_MINUTE, FIVE_MINUTE,
                      TEN_MINUTE, FIFTEEN_MINUTE, THIRTY_MINUTE, ONE_HOUR, ONE_DAY
            from_date: Start date in format "YYYY-MM-DD HH:MM" (default: yesterday)
            to_date: End date in format "YYYY-MM-DD HH:MM" (default: today)

        Returns:
            List of candles with format:
            [
                {
                    'timestamp': datetime,
                    'open': float,
                    'high': float,
                    'low': float,
                    'close': float,
                    'volume': int
                },
                ...
            ]
        """
        try:

            # Get token and exchange
            token, exchange, trading_symbol = self.symbol_mapper.get_token(symbol)

            # Use a single 'now' for consistency
            now = datetime.now()
            if to_date is None:
                to_date = now.strftime("%Y-%m-%d %H:%M")
            if from_date is None:
                from_date = (now - timedelta(days=1)).strftime("%Y-%m-%d 09:15")

            logger.info(
                f"[AngelOne] Fetching historical data for {symbol} "
                f"({timeframe}) from {from_date} to {to_date}"
            )

            # Prepare request
            params = {
                "exchange": exchange,
                "symboltoken": token,
                "interval": timeframe,
                "fromdate": from_date,
                "todate": to_date
            }

            # Fetch candle data
            response = self.smart_api.getCandleData(params)

            if not response or response.get('status') == False:
                error_msg = response.get('message', 'Unknown error') if response else 'No response'
                logger.error(f"[AngelOne] Failed to fetch history: {error_msg}")
                return []

            # Parse candle data
            candles = []
            data = response.get('data', [])

            for candle in data:
                # Angel One returns: [timestamp, open, high, low, close, volume]
                if len(candle) >= 6:
                    candles.append({
                        'timestamp': datetime.strptime(candle[0], "%Y-%m-%dT%H:%M:%S%z"),
                        'open': float(candle[1]),
                        'high': float(candle[2]),
                        'low': float(candle[3]),
                        'close': float(candle[4]),
                        'volume': int(candle[5])
                    })

            logger.info(f"[AngelOne] Fetched {len(candles)} candles for {symbol}")
            return candles

        except Exception as e:
            logger.error(f"[AngelOne] Error fetching historical data: {e}")
            return []

    def close(self) -> None:
        """Close the broker connection."""
        logger.info("[AngelOne] Closing broker connection")
        self.is_authenticated = False

