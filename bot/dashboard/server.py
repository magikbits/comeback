"""
Dashboard server wrapper for running FastAPI in a separate thread.
"""
import logging
import threading
import uvicorn
from typing import Optional

from persistence.database import Database
from .api import app, set_database

logger = logging.getLogger(__name__)


class DashboardServer:
    """
    Manages the web dashboard server in a separate thread.
    """
    
    def __init__(self, database: Database, host: str = "127.0.0.1", port: int = 8000, enabled: bool = True):
        """
        Initialize dashboard server.
        
        Args:
            database: Database instance for the API
            host: Host to bind to
            port: Port to bind to
            enabled: Whether the dashboard is enabled
        """
        self.database = database
        self.host = host
        self.port = port
        self.enabled = enabled
        self.server_thread: Optional[threading.Thread] = None
        self.server: Optional[uvicorn.Server] = None
        
        # Set database for the API
        set_database(database)
        
        if self.enabled:
            logger.info(f"DashboardServer initialized (will run on http://{host}:{port})")
        else:
            logger.info("DashboardServer initialized but disabled")
    
    def start(self):
        """Start the dashboard server in a separate thread."""
        if not self.enabled:
            logger.info("Dashboard is disabled, not starting server")
            return
        
        if self.server_thread and self.server_thread.is_alive():
            logger.warning("Dashboard server is already running")
            return
        
        # Create uvicorn config
        config = uvicorn.Config(
            app=app,
            host=self.host,
            port=self.port,
            log_level="info",
            access_log=False
        )
        
        self.server = uvicorn.Server(config)
        
        # Start server in a separate thread
        self.server_thread = threading.Thread(
            target=self._run_server,
            name="DashboardServerThread",
            daemon=True
        )
        self.server_thread.start()
        
        logger.info(f"Dashboard server started at http://{self.host}:{self.port}")
        logger.info(f"Access the dashboard at http://{self.host}:{self.port}")
        logger.info(f"API documentation at http://{self.host}:{self.port}/docs")
    
    def _run_server(self):
        """Run the uvicorn server (called in separate thread)."""
        try:
            self.server.run()
        except Exception as e:
            logger.error(f"Dashboard server error: {e}", exc_info=True)
    
    def stop(self):
        """Stop the dashboard server."""
        if not self.enabled:
            return
        
        if self.server:
            logger.info("Stopping dashboard server...")
            self.server.should_exit = True
            
            if self.server_thread:
                self.server_thread.join(timeout=5)
            
            logger.info("Dashboard server stopped")
    
    def enable(self):
        """Enable and start the dashboard."""
        if not self.enabled:
            self.enabled = True
            self.start()
            logger.info("Dashboard enabled and started")
    
    def disable(self):
        """Disable and stop the dashboard."""
        if self.enabled:
            self.enabled = False
            self.stop()
            logger.info("Dashboard disabled and stopped")

