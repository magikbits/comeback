import queue
import logging
from collections import defaultdict
from threading import Thread
from core.event import EventType, Event

logger = logging.getLogger(__name__)

EVENT_CHECK_TIMEOUT = 1.0 # 1 Second Timeout

class Engine:
    """
    The "Kernel" of the trading bot.
    It manages the event queue and dispatches events to registered handlers.
    """
    def __init__(self):
        # Thread-safe queue for events
        self._queue = queue.Queue()
        
        # Dictionary to map EventTypes to a list of handler functions
        # Key: EventType, Value: List[functions]
        self._handlers = defaultdict(list)
        
        # Control flag for the main loop
        self._active = False
        
        # The thread that runs the engine
        self._thread = None

    def start(self):
        """
        Starts the engine in a separate thread.
        This allows the main program to do other things (like listen to WebSockets).
        """
        self._active = True
        self._thread = Thread(target=self._run, name="EngineThread")
        self._thread.start()
        logger.info("Event Engine started")
    
    def stop(self):
        """
        Stops the engine gracefully.
        """
        self._active = False
        if self._thread:
            self._thread.join()
        logger.info("Event Engine stopped")

    def put(self, event):
        """
        Push an event onto the queue.
        This is called by Adapters (pushing Ticks) or Strategies (pushing Signals).
        """
        self._queue.put(event)

    
    def register(self, event_type : 'EventType', handler):
        """
        Subscribe a function to a specific event type.
        """
        if handler not in self._handlers[event_type]:
            self._handlers[event_type].append(handler)

    def unregister(self, event_type : 'EventType', handler):
        """
        Unsubscribe a function.
        """
        if handler in self._handlers[event_type]:
            self._handlers[event_type].remove(handler)

    def _run(self):
        """
        The continuous loop that processes events.
        Runs in its own thread.
        """
        while self._active:
            try:
                # Wait for an event with a 1-second timeout
                # Timeout is needed so we can check self._active periodically
                event = self._queue.get(timeout=EVENT_CHECK_TIMEOUT)
                self._process(event)
            except queue.Empty:
                # No events found, just continue the loop
                continue
            except Exception as e:
                logger.critical(f"CRITICAL ERROR in Event Engine: {e}", exc_info=True)

    def _process(self, event : 'Event'):
        """
        Dispatches the event to all listening handlers.
        """
        if event.type not in self._handlers:
            return
        for handler in self._handlers[event.type]:
            try:
                handler(event)
            except Exception as e:
                logger.error(f"ERROR executing handler {handler.__name__}: {e}", exc_info=True)
