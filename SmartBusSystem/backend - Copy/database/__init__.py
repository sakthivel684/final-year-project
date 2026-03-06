# backend/database/__init__.py
# Makes the database folder a Python package
from .db_config import get_connection, execute_query

__all__ = ["get_connection", "execute_query"]
