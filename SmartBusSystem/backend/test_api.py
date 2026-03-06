"""
Test Script — Smart Bus Backend API
─────────────────────────────────────
Run all API endpoints and verify expected responses.
Start the Flask server first: python app.py

Usage:
    cd SmartBusSystem/backend
    python test_api.py
"""

import requests
import json
from datetime import date

BASE = "http://127.0.0.1:5000"
PASS = "✅"
FAIL = "❌"


def test(title: str, method: str, endpoint: str, payload=None, expected_status=200):
    url = BASE + endpoint
    try:
        if method == "GET":
            r = requests.get(url, params=payload, timeout=5)
        else:
            r = requests.post(url, json=payload, timeout=5)

        status = PASS if r.status_code == expected_status else FAIL
        print(f"\n{status} {title}")
        print(f"   {method} {endpoint}  →  HTTP {r.status_code}")
        try:
            body = r.json()
            print(f"   Response: {json.dumps(body, indent=6)[:300]}")
        except Exception:
            print(f"   Response: {r.text[:200]}")
        return r
    except requests.exceptions.ConnectionError:
        print(f"\n{FAIL} {title}")
        print(f"   Cannot connect. Is Flask running? (python app.py)")
        return None


if __name__ == "__main__":
    print("=" * 60)
    print("  Smart Bus API Test Suite")
    print("=" * 60)

    # 1 — Health check
    test("Health Check", "GET", "/health")

    # 2 — Mark attendance IN (first scan)
    test("Mark Attendance IN  (TN01AB1234 — 1st scan)",
         "POST", "/mark_attendance",
         {"plate_number": "TN01AB1234", "confidence": 0.95})

    # 3 — Mark attendance OUT (second scan)
    test("Mark Attendance OUT (TN01AB1234 — 2nd scan)",
         "POST", "/mark_attendance",
         {"plate_number": "TN01AB1234", "confidence": 0.88})

    # 4 — Third scan should be ignored
    test("Mark Attendance IGNORED (TN01AB1234 — 3rd scan)",
         "POST", "/mark_attendance",
         {"plate_number": "TN01AB1234", "confidence": 0.91})

    # 5 — Unknown plate
    test("Unknown Plate (should 404)",
         "POST", "/mark_attendance",
         {"plate_number": "XX99ZZ0000", "confidence": 0.80},
         expected_status=404)

    # 6 — Get attendance today
    test("Get Attendance (today)", "GET", "/attendance",
         {"date": date.today().isoformat()})

    # 7 — Update location for bus 1
    test("Update Location (bus_id=1)",
         "POST", "/update_location",
         {"bus_id": 1, "latitude": 13.0827, "longitude": 80.2707,
          "speed": 42.5, "heading": 180.0, "accuracy": 4.2})

    # 8 — Get all locations
    test("Get All Locations", "GET", "/location")

    # 9 — Get location for specific bus
    test("Get Location (bus_id=1)", "GET", "/location", {"bus_id": 1})

    print("\n" + "=" * 60)
    print("  Test suite complete!")
    print("=" * 60)
