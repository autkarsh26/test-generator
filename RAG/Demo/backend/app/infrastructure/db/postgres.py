"""PostgreSQL database connection."""

from typing import Optional
import psycopg2
from psycopg2.pool import ThreadedConnectionPool

from app.config.secrets import secrets
from app.config.settings import settings


class PostgresDB:
    """PostgreSQL database connection manager."""
    
    def __init__(self, min_connections: int = 1, max_connections: int = 10):
        self.pool: Optional[ThreadedConnectionPool] = None
        self.min_connections = min_connections
        self.max_connections = max_connections
    
    def connect(self):
        """Initialize the connection pool."""
        if not secrets.database_url:
            raise ValueError("Database URL not configured")
        
        self.pool = ThreadedConnectionPool(
            self.min_connections,
            self.max_connections,
            secrets.database_url
        )
    
    def get_connection(self):
        """Get a connection from the pool."""
        if not self.pool:
            self.connect()
        return self.pool.getconn()
    
    def release_connection(self, conn):
        """Release a connection back to the pool."""
        if self.pool:
            self.pool.putconn(conn)
    
    def close(self):
        """Close all connections in the pool."""
        if self.pool:
            self.pool.closeall()


# Global database instance
db = PostgresDB()


def get_db():
    """Get database connection."""
    conn = db.get_connection()
    try:
        yield conn
    finally:
        db.release_connection(conn)