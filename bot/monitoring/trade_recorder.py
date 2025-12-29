"""
Trade recorder that listens to order events and persists filled trades.
"""
import logging
from datetime import datetime
from typing import Dict, Optional
from collections import defaultdict

from core.event import EventType
from core.constants import Status
from persistence.database import Database
from persistence.models import Trade

logger = logging.getLogger(__name__)


class TradeRecorder:
    """
    Monitors ORDER events and records filled trades to database.
    Calculates P&L by tracking position cost basis.
    """
    
    def __init__(self, engine, database: Database, enabled: bool = True):
        """
        Initialize trade recorder.
        
        Args:
            engine: Event engine to subscribe to
            database: Database instance for persistence
            enabled: Whether recording is enabled
        """
        self.engine = engine
        self.database = database
        self.enabled = enabled
        
        # Track position cost basis for P&L calculation
        # Format: {symbol: {'quantity': int, 'total_cost': float}}
        self.positions: Dict[str, Dict[str, float]] = defaultdict(lambda: {'quantity': 0, 'total_cost': 0.0})
        
        if self.enabled:
            self._register()
            logger.info("TradeRecorder initialized and enabled")
        else:
            logger.info("TradeRecorder initialized but disabled")
    
    def _register(self):
        """Register event handlers with the engine."""
        self.engine.register(EventType.ORDER, self._on_order)
        logger.debug("TradeRecorder registered for ORDER events")
    
    def _unregister(self):
        """Unregister event handlers from the engine."""
        self.engine.unregister(EventType.ORDER, self._on_order)
        logger.debug("TradeRecorder unregistered from ORDER events")
    
    def _on_order(self, event):
        """
        Handle ORDER events and record filled trades.
        
        Args:
            event: Order event from the engine
        """
        if not self.enabled:
            return
        
        # Only process FILLED orders
        status = event.data.get('status')
        if status != Status.FILLED:
            return
        
        try:
            # Extract order data
            order_id = event.data.get('order_id', 'unknown')
            symbol = event.data.get('symbol')
            side = event.data.get('direction')  # BUY or SELL
            quantity = event.data.get('quantity')
            price = event.data.get('price')
            
            if not all([symbol, side, quantity, price]):
                logger.warning(f"Incomplete order data: {event.data}")
                return
            
            # Calculate total value
            total_value = price * quantity
            
            # Calculate P&L
            pnl = self._calculate_pnl(symbol, side, quantity, price)
            
            # Update position tracking
            self._update_position(symbol, side, quantity, price)
            
            # Create trade record
            trade = Trade(
                id=None,
                timestamp=datetime.now(),
                order_id=order_id,
                symbol=symbol,
                side=side,
                quantity=quantity,
                price=price,
                total_value=total_value,
                pnl=pnl
            )
            
            # Persist to database
            trade_id = self.database.insert_trade(trade)
            pnl_str = f"${pnl:.2f}" if pnl is not None else "N/A"
            logger.info(f"Recorded trade {trade_id}: {side} {quantity} {symbol} @ ${price} (P&L: {pnl_str})")
            
        except Exception as e:
            logger.error(f"Failed to record trade: {e}", exc_info=True)
    
    def _calculate_pnl(self, symbol: str, side: str, quantity: int, price: float) -> Optional[float]:
        """
        Calculate P&L for a trade based on position cost basis.
        
        Args:
            symbol: Trading symbol
            side: BUY or SELL
            quantity: Number of shares
            price: Execution price
            
        Returns:
            P&L amount or None if it's a buy (opening position)
        """
        position = self.positions[symbol]
        
        if side == 'SELL':
            # Selling - calculate P&L
            if position['quantity'] > 0:
                avg_cost = position['total_cost'] / position['quantity']
                pnl = (price - avg_cost) * quantity
                return round(pnl, 2)
            else:
                # Short selling - no P&L calculation for now
                return None
        else:
            # Buying - no P&L yet
            return None
    
    def _update_position(self, symbol: str, side: str, quantity: int, price: float):
        """
        Update position tracking for cost basis calculation.
        
        Args:
            symbol: Trading symbol
            side: BUY or SELL
            quantity: Number of shares
            price: Execution price
        """
        position = self.positions[symbol]
        
        if side == 'BUY':
            # Add to position
            position['quantity'] += quantity
            position['total_cost'] += price * quantity
        elif side == 'SELL':
            # Reduce position
            if position['quantity'] >= quantity:
                # Calculate proportional cost to remove
                if position['quantity'] > 0:
                    avg_cost = position['total_cost'] / position['quantity']
                    position['total_cost'] -= avg_cost * quantity
                position['quantity'] -= quantity
            else:
                logger.warning(f"Selling more than owned for {symbol}: have {position['quantity']}, selling {quantity}")
    
    def enable(self):
        """Enable trade recording."""
        if not self.enabled:
            self.enabled = True
            self._register()
            logger.info("TradeRecorder enabled")
    
    def disable(self):
        """Disable trade recording."""
        if self.enabled:
            self.enabled = False
            self._unregister()
            logger.info("TradeRecorder disabled")
    
    def get_position_summary(self) -> Dict[str, Dict[str, float]]:
        """
        Get current position summary.
        
        Returns:
            Dictionary of positions by symbol
        """
        return dict(self.positions)

