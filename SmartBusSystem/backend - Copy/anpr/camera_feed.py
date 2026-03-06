"""
Camera Feed Processor
─────────────────────
Continuously reads frames from a webcam or IP camera,
runs ANPR detection, and calls the backend API to mark attendance
when a valid plate is recognised.

Run:
    python camera_feed.py              # Webcam (index 0)
    python camera_feed.py --source 1   # Second webcam
    python camera_feed.py --source "rtsp://192.168.1.10/live"  # IP camera
"""

import cv2
import time
import logging
import argparse
import requests
from datetime import datetime
from anpr.detector import ANPRDetector

# ── Logging setup ──────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
)
logger = logging.getLogger("camera_feed")

# ── Backend API endpoint ───────────────────────────────────────────────────
API_URL = "http://127.0.0.1:5000/mark_attendance"

# ── Detection throttle: ignore re-detections within N seconds per plate ───
THROTTLE_SECONDS = 30


class CameraProcessor:
    """
    Reads frames from a camera source and triggers attendance marking.

    Attributes:
        source         : Camera index (int) or RTSP URL (str)
        detector       : ANPRDetector instance
        last_seen      : Dict mapping plate → last timestamp (throttling)
    """

    def __init__(self, source=0):
        self.source = source
        self.detector = ANPRDetector()
        self.last_seen: dict[str, float] = {}

    def run(self):
        """Main loop — opens the camera and processes frames indefinitely."""
        cap = cv2.VideoCapture(self.source)

        if not cap.isOpened():
            logger.error(f"Cannot open camera source: {self.source}")
            return

        logger.info(f"Camera opened. Source: {self.source}. Press 'q' to quit.")
        frame_count = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                logger.warning("Failed to read frame. Retrying …")
                time.sleep(0.5)
                continue

            frame_count += 1

            # Process every 5th frame for performance
            if frame_count % 5 == 0:
                plate_text, confidence, annotated = self.detector.detect(frame)

                if plate_text:
                    self._handle_detection(plate_text, confidence)

                # Show annotated frame
                cv2.imshow("Smart Bus ANPR", annotated)
            else:
                cv2.imshow("Smart Bus ANPR", frame)

            # Press 'q' to quit the feed
            if cv2.waitKey(1) & 0xFF == ord("q"):
                logger.info("Quit signal received.")
                break

        cap.release()
        cv2.destroyAllWindows()

    # ------------------------------------------------------------------
    def _handle_detection(self, plate_text: str, confidence: float):
        """
        Throttle duplicate detections and call the backend API.

        Args:
            plate_text (str)  : Validated plate number
            confidence (float): YOLO confidence score
        """
        now = time.time()
        last_time = self.last_seen.get(plate_text, 0)

        # Ignore if we saw this plate recently
        if now - last_time < THROTTLE_SECONDS:
            return

        self.last_seen[plate_text] = now
        logger.info(f"New detection → Plate: {plate_text}  Confidence: {confidence:.2f}")

        # Call backend to mark attendance
        try:
            response = requests.post(
                API_URL,
                json={
                    "plate_number": plate_text,
                    "confidence":   round(confidence, 4),
                    "timestamp":    datetime.utcnow().isoformat(),
                },
                timeout=5,
            )
            if response.ok:
                data = response.json()
                logger.info(f"Attendance marked → Status: {data.get('status')}  Bus: {data.get('bus_number')}")
            else:
                logger.warning(f"API responded with {response.status_code}: {response.text}")

        except requests.exceptions.ConnectionError:
            logger.error("Cannot reach backend API. Is Flask running?")
        except requests.exceptions.Timeout:
            logger.error("Backend API timed out.")


# ── Entry point ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Smart Bus ANPR Camera Feed")
    parser.add_argument(
        "--source",
        default=0,
        help="Camera index (0, 1, …) or RTSP stream URL",
    )
    args = parser.parse_args()

    # Convert source to int if it looks like a number
    source = int(args.source) if str(args.source).isdigit() else args.source

    processor = CameraProcessor(source=source)
    processor.run()
