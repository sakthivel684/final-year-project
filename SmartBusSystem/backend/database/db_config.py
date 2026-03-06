"""
Database Configuration & Connection Pool
Manages MySQL connections using mysql-connector-python
"""

import mysql.connector
from mysql.connector import pooling
import logging
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)

# -------------------------------------------------------
# Database connection pool configuration
# -------------------------------------------------------
DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "user":     os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "smart_bus_db"),
    "port":     int(os.getenv("DB_PORT", 3306)),
}

# Create a thread-safe connection pool (up to 5 concurrent connections)
try:
    _pool = mysql.connector.pooling.MySQLConnectionPool(
        pool_name="smart_bus_pool",
        pool_size=5,
        **DB_CONFIG
    )
    logger.info("Database connection pool created successfully.")
except mysql.connector.Error as err:
    logger.error(f"Failed to create database pool: {err}")
    _pool = None


def get_connection():
    """
    Retrieve a connection from the pool.
    Raises RuntimeError if pool is unavailable.
    """
    if _pool is None:
        raise RuntimeError("Database connection pool is not initialized.")
    return _pool.get_connection()


def execute_query(query: str, params: tuple = None, fetch: bool = False):
    """
    Execute a SQL query using a pooled connection.

    Args:
        query  (str)  : SQL statement to execute
        params (tuple): Query parameters (prevents SQL injection)
        fetch  (bool) : If True, return fetched rows; else return lastrowid

    Returns:
        list of dicts (if fetch=True) or int (lastrowid)
    """
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)  # Returns results as dicts
        cursor.execute(query, params or ())

        if fetch:
            results = cursor.fetchall()
            return results
        else:
            conn.commit()
            return cursor.lastrowid

    except mysql.connector.Error as err:
        logger.error(f"Database query error: {err} | Query: {query}")
        if conn:
            conn.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()  # Returns connection back to pool
