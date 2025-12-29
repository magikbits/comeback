"""
SQLite database management for trade recording.
"""
import sqlite3
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
from .models import Trade

logger = logging.getLogger(__name__)


class Database:
    """Manages SQLite database for trade persistence."""
    
    def __init__(self, db_path: str = "trades.db"):
        """
        Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.conn = None
        self._initialize_db()
    
    def _initialize_db(self):
        """Create database connection and tables if they don't exist."""
        try:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
            self._create_tables()
            logger.info(f"Database initialized at {self.db_path}")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}", exc_info=True)
            raise
    
    def _create_tables(self):
        """Create the trades table if it doesn't exist."""
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            order_id TEXT NOT NULL,
            symbol TEXT NOT NULL,
            side TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            total_value REAL NOT NULL,
            pnl REAL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        create_index_sql = """
        CREATE INDEX IF NOT EXISTS idx_trades_timestamp ON trades(timestamp);
        CREATE INDEX IF NOT EXISTS idx_trades_symbol ON trades(symbol);
        CREATE INDEX IF NOT EXISTS idx_trades_side ON trades(side);
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.executescript(create_table_sql)
            cursor.executescript(create_index_sql)
            self.conn.commit()
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Failed to create tables: {e}", exc_info=True)
            raise
    
    def insert_trade(self, trade: Trade) -> int:
        """
        Insert a new trade into the database.
        
        Args:
            trade: Trade object to insert
            
        Returns:
            ID of the inserted trade
        """
        insert_sql = """
        INSERT INTO trades (timestamp, order_id, symbol, side, quantity, price, total_value, pnl)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(insert_sql, (
                trade.timestamp.isoformat() if isinstance(trade.timestamp, datetime) else trade.timestamp,
                trade.order_id,
                trade.symbol,
                trade.side,
                trade.quantity,
                trade.price,
                trade.total_value,
                trade.pnl
            ))
            self.conn.commit()
            trade_id = cursor.lastrowid
            logger.debug(f"Inserted trade {trade_id}: {trade.side} {trade.quantity} {trade.symbol} @ {trade.price}")
            return trade_id
        except Exception as e:
            logger.error(f"Failed to insert trade: {e}", exc_info=True)
            self.conn.rollback()
            raise
    
    def get_all_trades(self, limit: int = 100, offset: int = 0, 
                       symbol: Optional[str] = None,
                       side: Optional[str] = None,
                       start_date: Optional[str] = None,
                       end_date: Optional[str] = None) -> List[Trade]:
        """
        Retrieve trades with optional filtering.
        
        Args:
            limit: Maximum number of trades to return
            offset: Number of trades to skip
            symbol: Filter by symbol
            side: Filter by side (BUY/SELL)
            start_date: Filter by start date (ISO format)
            end_date: Filter by end date (ISO format)
            
        Returns:
            List of Trade objects
        """
        query = "SELECT * FROM trades WHERE 1=1"
        params = []
        
        if symbol:
            query += " AND symbol = ?"
            params.append(symbol)
        
        if side:
            query += " AND side = ?"
            params.append(side)
        
        if start_date:
            query += " AND timestamp >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND timestamp <= ?"
            params.append(end_date)
        
        query += " ORDER BY timestamp DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        try:
            cursor = self.conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()

            trades = []
            for row in rows:
                trade = Trade(
                    id=row['id'],
                    timestamp=datetime.fromisoformat(row['timestamp']),
                    order_id=row['order_id'],
                    symbol=row['symbol'],
                    side=row['side'],
                    quantity=row['quantity'],
                    price=row['price'],
                    total_value=row['total_value'],
                    pnl=row['pnl']
                )
                trades.append(trade)

            return trades
        except Exception as e:
            logger.error(f"Failed to retrieve trades: {e}", exc_info=True)
            return []

    def get_trade_count(self, symbol: Optional[str] = None,
                       side: Optional[str] = None,
                       start_date: Optional[str] = None,
                       end_date: Optional[str] = None) -> int:
        """
        Get total count of trades with optional filtering.

        Args:
            symbol: Filter by symbol
            side: Filter by side (BUY/SELL)
            start_date: Filter by start date (ISO format)
            end_date: Filter by end date (ISO format)

        Returns:
            Total count of trades
        """
        query = "SELECT COUNT(*) as count FROM trades WHERE 1=1"
        params = []

        if symbol:
            query += " AND symbol = ?"
            params.append(symbol)

        if side:
            query += " AND side = ?"
            params.append(side)

        if start_date:
            query += " AND timestamp >= ?"
            params.append(start_date)

        if end_date:
            query += " AND timestamp <= ?"
            params.append(end_date)

        try:
            cursor = self.conn.cursor()
            cursor.execute(query, params)
            result = cursor.fetchone()
            return result['count'] if result else 0
        except Exception as e:
            logger.error(f"Failed to get trade count: {e}", exc_info=True)
            return 0

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get trading statistics.

        Returns:
            Dictionary with statistics
        """
        stats_sql = """
        SELECT
            COUNT(*) as total_trades,
            SUM(CASE WHEN side = 'BUY' THEN 1 ELSE 0 END) as total_buys,
            SUM(CASE WHEN side = 'SELL' THEN 1 ELSE 0 END) as total_sells,
            SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as winning_trades,
            SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) as losing_trades,
            SUM(pnl) as total_pnl,
            AVG(pnl) as avg_pnl,
            MAX(pnl) as max_pnl,
            MIN(pnl) as min_pnl,
            COUNT(DISTINCT symbol) as symbols_traded
        FROM trades
        """

        try:
            cursor = self.conn.cursor()
            cursor.execute(stats_sql)
            row = cursor.fetchone()

            if row:
                total_trades = row['total_trades'] or 0
                winning_trades = row['winning_trades'] or 0
                losing_trades = row['losing_trades'] or 0

                win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0

                return {
                    'total_trades': total_trades,
                    'total_buys': row['total_buys'] or 0,
                    'total_sells': row['total_sells'] or 0,
                    'winning_trades': winning_trades,
                    'losing_trades': losing_trades,
                    'win_rate': round(win_rate, 2),
                    'total_pnl': round(row['total_pnl'] or 0, 2),
                    'avg_pnl': round(row['avg_pnl'] or 0, 2),
                    'max_pnl': round(row['max_pnl'] or 0, 2),
                    'min_pnl': round(row['min_pnl'] or 0, 2),
                    'symbols_traded': row['symbols_traded'] or 0
                }
            else:
                return self._empty_stats()
        except Exception as e:
            logger.error(f"Failed to get statistics: {e}", exc_info=True)
            return self._empty_stats()

    def _empty_stats(self) -> Dict[str, Any]:
        """Return empty statistics dictionary."""
        return {
            'total_trades': 0,
            'total_buys': 0,
            'total_sells': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'win_rate': 0,
            'total_pnl': 0,
            'avg_pnl': 0,
            'max_pnl': 0,
            'min_pnl': 0,
            'symbols_traded': 0
        }

    def clear_all_trades(self) -> int:
        """
        Delete all trades from the database.

        Returns:
            Number of trades deleted
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT COUNT(*) as count FROM trades")
            count = cursor.fetchone()['count']

            cursor.execute("DELETE FROM trades")
            self.conn.commit()

            logger.info(f"Cleared {count} trades from database")
            return count
        except Exception as e:
            logger.error(f"Failed to clear trades: {e}", exc_info=True)
            self.conn.rollback()
            raise

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")

    def __del__(self):
        """Cleanup on deletion."""
        self.close()

