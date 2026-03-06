"""
Flask REST API Routes
─────────────────────
Attendance Routes:
    POST /mark_attendance  → Detect plate and mark IN/OUT
    GET  /attendance       → Fetch attendance records (optional ?date=YYYY-MM-DD)

Location Routes:
    POST /update_location  → Receive GPS coordinates from mobile app
    GET  /location         → Get latest bus location(s) (optional ?bus_id=N)
"""

from flask import Blueprint, request, jsonify
import logging
from services.attendance_service import mark_attendance, get_attendance
from services.location_service import update_location, get_latest_location

routes_bp = Blueprint("routes", __name__)
logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════════
#  ATTENDANCE ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════

@routes_bp.route("/mark_attendance", methods=["POST"])
def api_mark_attendance():
    """
    Mark attendance for a detected plate number.

    Request JSON:
        {
            "plate_number": "TN01AB1234",
            "confidence":   0.92,
            "timestamp":    "2024-01-15T08:30:00"   (optional)
        }

    Response JSON:
        {
            "status":     "IN",
            "bus_number": "BUS-101",
            "message":    "Attendance marked as IN for bus BUS-101"
        }
    """
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "Request body must be JSON."}), 400

    plate_number = data.get("plate_number", "").strip().upper()
    if not plate_number:
        return jsonify({"error": "'plate_number' field is required."}), 400

    confidence = float(data.get("confidence", 0.0))

    try:
        result = mark_attendance(plate_number, confidence)
        if "error" in result:
            return jsonify(result), 404
        return jsonify(result), 200

    except Exception as exc:
        logger.exception(f"Error in mark_attendance: {exc}")
        return jsonify({"error": "Internal server error."}), 500


@routes_bp.route("/attendance", methods=["GET"])
def api_get_attendance():
    """
    Retrieve attendance records.

    Query Params:
        date (str): YYYY-MM-DD (defaults to today)

    Response JSON:
        [
            {
                "id": 1,
                "bus_number": "BUS-101",
                "plate_number": "TN01AB1234",
                "driver_name": "Rajesh Kumar",
                "conductor_name": "Anand Vel",
                "status": "IN",
                "detected_at": "2024-01-15 08:30:00",
                "confidence_score": 0.92
            },
            ...
        ]
    """
    date_str = request.args.get("date")  # e.g. ?date=2024-01-15

    try:
        records = get_attendance(date_str)
        return jsonify({"count": len(records), "records": records}), 200

    except Exception as exc:
        logger.exception(f"Error in get_attendance: {exc}")
        return jsonify({"error": "Internal server error."}), 500


# ══════════════════════════════════════════════════════════════════════════
#  LOCATION ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════

@routes_bp.route("/update_location", methods=["POST"])
def api_update_location():
    """
    Receive GPS coordinates from the driver's mobile app.

    Request JSON:
        {
            "bus_id":    1,
            "latitude":  13.0827,
            "longitude": 80.2707,
            "speed":     45.2,
            "heading":   90.0,
            "accuracy":  5.0
        }

    Response JSON:
        {
            "record_id": 42,
            "message":   "Location updated for bus_id 1"
        }
    """
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "Request body must be JSON."}), 400

    required = ["bus_id", "latitude", "longitude"]
    missing = [f for f in required if f not in data]
    if missing:
        return jsonify({"error": f"Missing required fields: {missing}"}), 400

    try:
        result = update_location(
            bus_id    = int(data["bus_id"]),
            latitude  = float(data["latitude"]),
            longitude = float(data["longitude"]),
            speed     = float(data.get("speed", 0.0)),
            heading   = float(data.get("heading", 0.0)),
            accuracy  = float(data.get("accuracy", 0.0)),
        )
        if "error" in result:
            return jsonify(result), 400
        return jsonify(result), 200

    except (ValueError, TypeError) as exc:
        return jsonify({"error": f"Invalid data types: {exc}"}), 400
    except Exception as exc:
        logger.exception(f"Error in update_location: {exc}")
        return jsonify({"error": "Internal server error."}), 500


@routes_bp.route("/location", methods=["GET"])
def api_get_location():
    """
    Fetch latest GPS location for all buses or a specific bus.

    Query Params:
        bus_id (int): Optional — filter by bus ID

    Response JSON:
        [
            {
                "bus_id": 1,
                "bus_number": "BUS-101",
                "plate_number": "TN01AB1234",
                "route": "Chennai Central - Tambaram",
                "latitude": 13.0827,
                "longitude": 80.2707,
                "speed": 45.2,
                "logged_at": "2024-01-15 08:32:10"
            },
            ...
        ]
    """
    bus_id = request.args.get("bus_id", type=int)  # e.g. ?bus_id=1

    try:
        rows = get_latest_location(bus_id)
        return jsonify({"count": len(rows), "locations": rows}), 200

    except Exception as exc:
        logger.exception(f"Error in get_location: {exc}")
        return jsonify({"error": "Internal server error."}), 500


# ── Health check ──────────────────────────────────────────────────────────
@routes_bp.route("/health", methods=["GET"])
def health_check():
    """Simple liveness probe endpoint."""
    return jsonify({"status": "ok", "service": "Smart Bus Backend API"}), 200
