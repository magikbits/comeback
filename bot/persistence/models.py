"""
Data models for persistence layer.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Trade:
    """Represents a completed trade."""
    id: Optional[int]
    timestamp: datetime
    order_id: str
    symbol: str
    side: str  # BUY or SELL
    quantity: int
    price: float
    total_value: float
    pnl: Optional[float] = None
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Trade':
        """Create Trade from dictionary."""
        return cls(
            id=data.get('id'),
            timestamp=datetime.fromisoformat(data['timestamp']) if isinstance(data.get('timestamp'), str) else data.get('timestamp'),
            order_id=data['order_id'],
            symbol=data['symbol'],
            side=data['side'],
            quantity=data['quantity'],
            price=data['price'],
            total_value=data['total_value'],
            pnl=data.get('pnl')
        )
    
    def to_dict(self) -> dict:
        """Convert Trade to dictionary."""
        return {
            'id': self.id,
            'timestamp': self.timestamp.isoformat() if isinstance(self.timestamp, datetime) else self.timestamp,
            'order_id': self.order_id,
            'symbol': self.symbol,
            'side': self.side,
            'quantity': self.quantity,
            'price': self.price,
            'total_value': self.total_value,
            'pnl': self.pnl
        }

