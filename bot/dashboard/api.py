"""
FastAPI web dashboard for trade monitoring.
"""
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from persistence.database import Database
from persistence.models import Trade

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Trading Bot Dashboard",
    description="Monitor and analyze trading bot performance",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global database instance (will be set by DashboardServer)
db: Optional[Database] = None


def set_database(database: Database):
    """Set the database instance for the API."""
    global db
    db = database
    logger.info("Database set for dashboard API")


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main dashboard HTML page."""
    html_path = Path(__file__).parent / "static" / "index.html"
    
    if html_path.exists():
        with open(html_path, 'r') as f:
            return HTMLResponse(content=f.read())
    else:
        return HTMLResponse(content="""
        <html>
            <head><title>Trading Dashboard</title></head>
            <body>
                <h1>Trading Bot Dashboard</h1>
                <p>Dashboard HTML not found. API is running at <a href="/docs">/docs</a></p>
            </body>
        </html>
        """)


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "database_connected": db is not None
    }


@app.get("/api/trades")
async def get_trades(
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of trades to return"),
    offset: int = Query(0, ge=0, description="Number of trades to skip"),
    symbol: Optional[str] = Query(None, description="Filter by symbol"),
    side: Optional[str] = Query(None, description="Filter by side (BUY/SELL)"),
    start_date: Optional[str] = Query(None, description="Filter by start date (ISO format)"),
    end_date: Optional[str] = Query(None, description="Filter by end date (ISO format)")
) -> Dict[str, Any]:
    """
    Get list of trades with optional filtering and pagination.
    
    Returns:
        Dictionary with trades list and metadata
    """
    if db is None:
        raise HTTPException(status_code=503, detail="Database not available")
    
    try:
        # Get trades
        trades = db.get_all_trades(
            limit=limit,
            offset=offset,
            symbol=symbol,
            side=side,
            start_date=start_date,
            end_date=end_date
        )
        
        # Get total count
        total_count = db.get_trade_count(
            symbol=symbol,
            side=side,
            start_date=start_date,
            end_date=end_date
        )
        
        # Convert trades to dictionaries
        trades_data = [trade.to_dict() for trade in trades]
        
        return {
            "trades": trades_data,
            "total": total_count,
            "limit": limit,
            "offset": offset,
            "has_more": (offset + len(trades_data)) < total_count
        }
    except Exception as e:
        logger.error(f"Error fetching trades: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/statistics")
async def get_statistics() -> Dict[str, Any]:
    """
    Get trading statistics.
    
    Returns:
        Dictionary with various trading statistics
    """
    if db is None:
        raise HTTPException(status_code=503, detail="Database not available")
    
    try:
        stats = db.get_statistics()
        return stats
    except Exception as e:
        logger.error(f"Error fetching statistics: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/symbols")
async def get_symbols() -> List[str]:
    """
    Get list of all traded symbols.

    Returns:
        List of unique symbols
    """
    if db is None:
        raise HTTPException(status_code=503, detail="Database not available")

    try:
        # Query distinct symbols from database
        cursor = db.conn.cursor()
        cursor.execute("SELECT DISTINCT symbol FROM trades ORDER BY symbol")
        rows = cursor.fetchall()
        symbols = [row['symbol'] for row in rows]
        return symbols
    except Exception as e:
        logger.error(f"Error fetching symbols: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/trades")
async def clear_all_trades() -> Dict[str, Any]:
    """
    Clear all trades from the database.

    Returns:
        Dictionary with number of trades deleted
    """
    if db is None:
        raise HTTPException(status_code=503, detail="Database not available")

    try:
        count = db.clear_all_trades()
        logger.info(f"Cleared {count} trades via API")
        return {
            "success": True,
            "message": f"Successfully cleared {count} trades",
            "deleted_count": count
        }
    except Exception as e:
        logger.error(f"Error clearing trades: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

