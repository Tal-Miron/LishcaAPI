"""
Database connection management with resource handling and error management.
Provides connection pooling and context managers for safe database operations.
"""

import psycopg2
from psycopg2 import pool
from contextlib import contextmanager
import logging
from typing import Optional, Generator
from config import DatabaseConfig
from exceptions import ConnectionError, DatabaseError

logger = logging.getLogger(__name__)


class DatabaseConnectionManager:
    """Manages database connections with connection pooling."""
    
    def __init__(self):
        self._pool: Optional[pool.SimpleConnectionPool] = None
        self._initialize_pool()
    
    def _initialize_pool(self):
        """Initialize the connection pool."""
        try:
            self._pool = pool.SimpleConnectionPool(
                minconn=DatabaseConfig.MIN_CONNECTIONS,
                maxconn=DatabaseConfig.MAX_CONNECTIONS,
                host=DatabaseConfig.HOST,
                database=DatabaseConfig.DATABASE,
                user=DatabaseConfig.USER,
                password=DatabaseConfig.PASSWORD,
                port=DatabaseConfig.PORT,
                connect_timeout=DatabaseConfig.CONNECTION_TIMEOUT
            )
            logger.info("Database connection pool initialized successfully")
        except psycopg2.Error as e:
            logger.error(f"Failed to initialize database pool: {e}")
            raise ConnectionError(f"Failed to initialize database connection pool: {e}")
    
    def get_connection(self) -> psycopg2.extensions.connection:
        """Get a connection from the pool."""
        if not self._pool:
            raise ConnectionError("Connection pool not initialized")
        
        try:
            connection = self._pool.getconn()
            if connection:
                connection.set_session(autocommit=False)
                return connection
            else:
                raise ConnectionError("Failed to get connection from pool")
        except psycopg2.Error as e:
            logger.error(f"Failed to get database connection: {e}")
            raise ConnectionError(f"Failed to get database connection: {e}")
    
    def release_connection(self, connection: psycopg2.extensions.connection):
        """Return a connection to the pool."""
        if not self._pool or not connection:
            return
        
        try:
            self._pool.putconn(connection)
        except psycopg2.Error as e:
            logger.warning(f"Error releasing connection: {e}")
    
    def close_all_connections(self):
        """Close all connections in the pool."""
        if self._pool:
            try:
                self._pool.closeall()
                logger.info("All database connections closed")
            except psycopg2.Error as e:
                logger.error(f"Error closing connections: {e}")
    
    @contextmanager
    def get_connection_context(self) -> Generator[psycopg2.extensions.connection, None, None]:
        """Context manager for safe connection handling."""
        connection = None
        try:
            connection = self.get_connection()
            yield connection
        except Exception as e:
            if connection:
                try:
                    connection.rollback()
                except psycopg2.Error:
                    pass  # Connection might already be closed
            raise
        finally:
            if connection:
                self.release_connection(connection)
    
    @contextmanager
    def get_cursor_context(self) -> Generator[psycopg2.extensions.cursor, None, None]:
        """Context manager for safe cursor handling with automatic transaction management."""
        with self.get_connection_context() as connection:
            cursor = None
            try:
                cursor = connection.cursor()
                yield cursor
                connection.commit()
            except Exception as e:
                connection.rollback()
                logger.error(f"Database operation failed, rolled back: {e}")
                raise DatabaseError(f"Database operation failed: {e}")
            finally:
                if cursor:
                    cursor.close()


# Global instance
db_manager = DatabaseConnectionManager()


@contextmanager
def get_db_connection() -> Generator[psycopg2.extensions.connection, None, None]:
    """Convenience function to get database connection context."""
    with db_manager.get_connection_context() as connection:
        yield connection


@contextmanager
def get_db_cursor() -> Generator[psycopg2.extensions.cursor, None, None]:
    """Convenience function to get database cursor context."""
    with db_manager.get_cursor_context() as cursor:
        yield cursor


def close_all_db_connections():
    """Close all database connections."""
    db_manager.close_all_connections()
