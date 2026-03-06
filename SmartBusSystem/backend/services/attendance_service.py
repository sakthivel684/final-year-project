"""
Attendance Service
──────────────────
Business logic for marking and retrieving bus attendance.

Rules:
  • First detection of a plate on a calendar day → status = 'IN'
  • Second detection of the same plate on the same day → status = 'OUT'
  • Subsequent detections on the same day are ignored
"""

import logging
from datetime import date
from database.db_config import execute_query

logger = logging.getLogger(__name__)


def mark_attendance(plate_number: str, confidence: float = 0.0, image_path: str = None) -> dict:
    """
    Determine IN/OUT status for a detected plate and insert an attendance record.

    Args:
        plate_number (str) : Detected licence plate string
        confidence   (float): YOLO detection confidence
        image_path   (str) : Optional path to the saved plate image

    Returns:
        dict with keys: status, bus_number, driver, conductor, message
    """
    # ── 1. Look up the bus by plate number ────────────────────────────
    bus = _get_bus_by_plate(plate_number)
    if not bus:
        logger.warning(f"Plate '{plate_number}' not registered in the system.")
        return {"error": f"Plate '{plate_number}' not found in database."}

    bus_id     = bus["id"]
    driver_id  = bus["driver_id"]
    conductor_id = bus["conductor_id"]

    # ── 2. Count how many times this bus was detected today ───────────
    today = date.today().isoformat()
    count_query = """
        SELECT COUNT(*) AS cnt
        FROM attendance
        WHERE bus_id = %s AND date = %s
    """
    rows = execute_query(count_query, (bus_id, today), fetch=True)
    detection_count = rows[0]["cnt"] if rows else 0

    # ── 3. Apply IN / OUT / ignore logic ──────────────────────────────
    if detection_count == 0:
        att_status = "IN"
    elif detection_count == 1:
        att_status = "OUT"
    else:
        msg = f"Bus {bus['bus_number']} already has IN/OUT for today. Ignoring."
        logger.info(msg)
        return {
            "message":    msg,
            "bus_number": bus["bus_number"],
            "status":     "IGNORED",
        }

    # ── 4. Insert attendance record ───────────────────────────────────
    insert_query = """
        INSERT INTO attendance
            (bus_id, plate_number, driver_id, conductor_id, status, confidence_score, image_path)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    execute_query(insert_query, (
        bus_id, plate_number, driver_id, conductor_id,
        att_status, confidence, image_path
    ))

    logger.info(f"Attendance marked → Bus: {bus['bus_number']}  Status: {att_status}")

    return {
        "status":     att_status,
        "bus_number": bus["bus_number"],
        "driver_id":  driver_id,
        "conductor_id": conductor_id,
        "message":    f"Attendance marked as {att_status} for bus {bus['bus_number']}",
    }


def get_attendance(date_str: str = None) -> list[dict]:
    """
    Retrieve attendance records, optionally filtered by date.

    Args:
        date_str (str): ISO date string (YYYY-MM-DD); defaults to today.

    Returns:
        List of attendance record dicts.
    """
    target_date = date_str or date.today().isoformat()

    query = """
        SELECT
            a.id,
            b.bus_number,
            b.plate_number,
            d.name     AS driver_name,
            d.employee_id AS driver_emp_id,
            c.name     AS conductor_name,
            c.employee_id AS conductor_emp_id,
            a.status,
            a.detected_at,
            a.confidence_score
        FROM attendance a
        JOIN buses     b ON a.bus_id     = b.id
        LEFT JOIN drivers    d ON a.driver_id    = d.id
        LEFT JOIN conductors c ON a.conductor_id = c.id
        WHERE a.date = %s
        ORDER BY a.detected_at DESC
    """
    records = execute_query(query, (target_date,), fetch=True)

    # Serialize datetime objects to strings for JSON compatibility
    for row in records:
        if row.get("detected_at"):
            row["detected_at"] = str(row["detected_at"])

    return records


# ── Helper ─────────────────────────────────────────────────────────────────
def _get_bus_by_plate(plate_number: str) -> dict | None:
    """Fetch bus row matching the given plate number."""
    query = "SELECT id, bus_number, driver_id, conductor_id FROM buses WHERE plate_number = %s"
    rows = execute_query(query, (plate_number,), fetch=True)
    return rows[0] if rows else None
