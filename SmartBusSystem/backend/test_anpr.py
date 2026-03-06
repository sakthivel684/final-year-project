"""
ANPR Offline Test Script
─────────────────────────
Tests the ANPR detector on still images without needing a live camera.

Usage:
    cd SmartBusSystem/backend
    python test_anpr.py --image path/to/bus_image.jpg

If no image is provided, a synthetic test image with a plate-like
rectangle is generated for basic pipeline verification.
"""

import cv2
import numpy as np
import argparse
import logging
from anpr.detector import ANPRDetector

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("test_anpr")


def create_synthetic_frame() -> np.ndarray:
    """
    Generate a simple test frame with a white rectangle (simulated plate).
    Useful for verifying the pipeline imports work correctly.
    """
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    frame[:] = (30, 30, 30)  # Dark background

    # Draw a white plate-like rectangle
    cv2.rectangle(frame, (220, 200), (420, 260), (255, 255, 255), -1)

    # Write fake plate text on it
    cv2.putText(frame, "TN01AB1234",
                (225, 248), cv2.FONT_HERSHEY_SIMPLEX,
                1.2, (0, 0, 0), 3)

    # Label the frame
    cv2.putText(frame, "SYNTHETIC TEST FRAME",
                (140, 50), cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (0, 200, 255), 2)
    return frame


def run_test(image_path: str | None):
    logger.info("Initializing ANPR Detector…")
    detector = ANPRDetector()

    if image_path:
        frame = cv2.imread(image_path)
        if frame is None:
            logger.error(f"Cannot read image: {image_path}")
            return
        logger.info(f"Testing on image: {image_path}")
    else:
        logger.info("No image provided — using synthetic test frame.")
        frame = create_synthetic_frame()

    plate_text, confidence, annotated = detector.detect(frame)

    print("\n" + "=" * 50)
    if plate_text:
        print(f"  ✅ Plate Detected : {plate_text}")
        print(f"  📊 Confidence     : {confidence:.2%}")
    else:
        print("  ⚠️  No valid plate detected.")
        print("  This is expected with the synthetic frame (no real plate region).")
        print("  Try with a real bus image using --image flag.")
    print("=" * 50)

    # Show the annotated result
    cv2.imshow("ANPR Test Result", annotated)
    print("\nPress any key to close the preview window…")
    cv2.waitKey(0)
    cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test ANPR detector on a still image")
    parser.add_argument("--image", type=str, default=None,
                        help="Path to bus image file (jpg/png)")
    args = parser.parse_args()
    run_test(args.image)
