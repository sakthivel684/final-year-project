"""
Location Service
─────────────────
Handles updating and fetching bus GPS locations.
"""

import logging
from database.db_config import execute_query

logger = logging.getLogger(__name__)


def update_location(bus_id: int, latitude: float, longitude: float,
                    speed: float = 0.0, heading: float = 0.0,
                    accuracy: float = 0.0) -> dict:
    """
    Insert a new GPS location log for the given bus.

    Args:
        bus_id    (int)  : Primary key of the bus
        latitude  (float): Latitude coordinate
        longitude (float): Longitude coordinate
        speed     (float): Speed in km/h (optional)
        heading   (float): Bearing in degrees (optional)
        accuracy  (float): GPS accuracy in metres (optional)

    Returns:
        dict with inserted record id and confirmation message
    """
    # Validate coordinate ranges
    if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
        return {"error": "Invalid GPS coordinates."}

    query = """
        INSERT INTO location_logs
            (bus_id, latitude, longitude, speed, heading, accuracy)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    record_id = execute_query(query, (bus_id, latitude, longitude, speed, heading, accuracy))

    logger.info(f"Location updated → Bus ID: {bus_id}  ({latitude}, {longitude})")

    return {
        "record_id": record_id,
        "message":   f"Location updated for bus_id {bus_id}",
    }


def get_latest_location(bus_id: int = None) -> list[dict]:
    """
    Retrieve the most recent GPS coordinates for all buses, or a specific bus.

    Args:
        bus_id (int): Optional — filter to a specific bus.

    Returns:
        List of dicts containing bus info and latest coordinates.
    """
    if bus_id:
        query = """
            SELECT
                b.id AS bus_id, b.bus_number, b.plate_number, b.route,
                ll.latitude, ll.longitude, ll.speed, ll.heading,
                ll.accuracy, ll.logged_at
            FROM location_logs ll
            JOIN buses b ON ll.bus_id = b.id
            WHERE ll.bus_id = %s
            ORDER BY ll.logged_at DESC
            LIMIT 1
        """
        rows = execute_query(query, (bus_id,), fetch=True)
    else:
        # Latest location for EACH bus (using a self-join trick)
        query = """
            SELECT
                b.id AS bus_id, b.bus_number, b.plate_number, b.route,
                ll.latitude, ll.longitude, ll.speed, ll.heading,
                ll.accuracy, ll.logged_at
            FROM location_logs ll
            JOIN buses b ON ll.bus_id = b.id
            WHERE ll.id = (
                SELECT MAX(id) FROM location_logs sub WHERE sub.bus_id = ll.bus_id
            )
            ORDER BY b.bus_number
        """
        rows = execute_query(query, fetch=True)

    # Serialize datetime for JSON
    for row in rows:
        if row.get("logged_at"):
            row["logged_at"] = str(row["logged_at"])

    return rows
