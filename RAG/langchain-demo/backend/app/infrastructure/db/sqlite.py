"""SQLite database connection."""

from typing import Optional
import sqlite3
from contextlib import contextmanager

from app.config.settings import settings


class SQLiteDB:
    """SQLite database connection manager."""
    
    def __init__(self, db_path: str = "api_qa_copilot.db"):
        self.db_path = db_path
        self._connection: Optional[sqlite3.Connection] = None
    
    def connect(self):
        """Initialize the database connection."""
        self._connection = sqlite3.connect(self.db_path)
        self._connection.row_factory = sqlite3.Row
    
    def get_connection(self) -> sqlite3.Connection:
        """Get the database connection."""
        if not self._connection:
            self.connect()
        return self._connection
    
    @contextmanager
    def cursor(self):
        """Get a cursor for database operations."""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            yield cursor
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
    
    def close(self):
        """Close the database connection."""
        if self._connection:
            self._connection.close()
            self._connection = None


# Global database instance
sqlite_db = SQLiteDB()


def get_db():
    """Get database connection."""
    yield sqlite_db.get_connection()