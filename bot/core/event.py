from datetime import datetime

class EventType:
    """
    Constants for all standard event types in the system
    """
    TICK = 'EVENT_TICK'     # Market Data Update
    BAR = 'EVENT_BAR'       # End-of-period bar (candle) data
    SIGNAL = 'EVENT_SIGNAL' # Strategy Generated Buy/Sell Signal
    ORDER = 'EVENT_ORDER'   # Order Status Update (Submitted, Filled, Cancelled)
    TRADE = 'EVENT_TRADE'   # System Logs (error, info)

class Event:
    """
    Standard data structure for passing data between layers.
    """
    def __init__(self, event_type, data=None):
        self.type = event_type
        self.data = data if data is not None else {}
        self.timestamp = datetime.now()

    def __str__(self):
        return f"""Event(
            type={self.type}, 
            timestamp={self.timestamp}, 
            data={self.data})
        """
