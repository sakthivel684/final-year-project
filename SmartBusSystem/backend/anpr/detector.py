"""
ANPR (Automatic Number Plate Recognition) Module
─────────────────────────────────────────────────
Pipeline:
  1. YOLOv8 detects the licence-plate region in each frame
  2. OpenCV pre-processes the cropped plate patch
  3. Tesseract OCR extracts the text
  4. A regex filter validates Indian-style plate numbers

Usage:
    detector = ANPRDetector()
    plate_text, confidence, annotated_frame = detector.detect(frame)
"""

import cv2
import numpy as np
import pytesseract
import re
import logging
import os
from pathlib import Path
from ultralytics import YOLO

logger = logging.getLogger(__name__)

# ── Tesseract binary path (Windows users) ──────────────────────────────────
# If you installed Tesseract OCR, set the path here.
# On Linux / Mac this is usually auto-detected.
TESSERACT_CMD = os.getenv(
    "TESSERACT_CMD",
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)
if os.path.exists(TESSERACT_CMD):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

# ── Indian plate number pattern  e.g. TN01AB1234 ──────────────────────────
PLATE_PATTERN = re.compile(r"^[A-Z]{2}\d{2}[A-Z]{1,2}\d{4}$")

# Directory where detected plate images are saved
SAVE_DIR = Path("detected_plates")
SAVE_DIR.mkdir(exist_ok=True)


class ANPRDetector:
    """
    Performs licence-plate detection and OCR on a single video frame.

    Attributes:
        model_path (str)         : Path to YOLOv8 weights (.pt file)
        confidence_threshold (float): Minimum YOLO detection confidence
    """

    def __init__(
        self,
        model_path: str = "models/best.pt",
        confidence_threshold: float = 0.5,
    ):
        self.confidence_threshold = confidence_threshold
        self._load_model(model_path)

    # ------------------------------------------------------------------
    # Model loading
    # ------------------------------------------------------------------
    def _load_model(self, model_path: str):
        """Load YOLOv8 model; fall back to pretrained nano model if not found."""
        if Path(model_path).exists():
            logger.info(f"Loading custom YOLOv8 model from: {model_path}")
            self.model = YOLO(model_path)
        else:
            logger.warning(
                f"Custom model not found at '{model_path}'. "
                "Using pretrained yolov8n as fallback."
            )
            self.model = YOLO("yolov8n.pt")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def detect(self, frame: np.ndarray):
        """
        Run the full ANPR pipeline on one frame.

        Args:
            frame (np.ndarray): BGR image from OpenCV

        Returns:
            Tuple[str | None, float, np.ndarray]:
                - Cleaned plate text (or None if not found / invalid)
                - Confidence score (0.0 – 1.0)
                - Frame annotated with bounding box and label
        """
        annotated = frame.copy()
        results = self.model(frame, verbose=False)

        best_plate = None
        best_conf = 0.0

        for result in results:
            for box in result.boxes:
                conf = float(box.conf[0])
                if conf < self.confidence_threshold:
                    continue

                # Extract bounding box
                x1, y1, x2, y2 = map(int, box.xyxy[0])

                # Crop the plate region from the frame
                plate_crop = frame[y1:y2, x1:x2]
                if plate_crop.size == 0:
                    continue

                # OCR the cropped patch
                plate_text = self._ocr_plate(plate_crop)

                if plate_text and conf > best_conf:
                    best_plate = plate_text
                    best_conf = conf

                    # Draw a bounding box on the annotated frame
                    cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    label = f"{plate_text} ({conf:.2f})"
                    cv2.putText(
                        annotated, label,
                        (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                        (0, 255, 0), 2
                    )

        if best_plate:
            logger.info(f"Detected plate: {best_plate} (conf={best_conf:.2f})")
            self._save_plate_image(frame, best_plate)

        return best_plate, best_conf, annotated

    # ------------------------------------------------------------------
    # OCR helpers
    # ------------------------------------------------------------------
    def _ocr_plate(self, crop: np.ndarray) -> str | None:
        """
        Pre-process a cropped plate image and run Tesseract OCR.

        Steps:
            1. Resize to 3× for better OCR accuracy
            2. Convert to grayscale
            3. Apply adaptive thresholding
            4. Run Tesseract with alphanumeric whitelist
        """
        # Step 1 – upscale
        h, w = crop.shape[:2]
        resized = cv2.resize(crop, (w * 3, h * 3), interpolation=cv2.INTER_CUBIC)

        # Step 2 – grayscale
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)

        # Step 3 – denoise + threshold
        gray = cv2.GaussianBlur(gray, (3, 3), 0)
        thresh = cv2.adaptiveThreshold(
            gray, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 11, 2
        )

        # Step 4 – Tesseract OCR
        config = r"--oem 3 --psm 7 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        raw_text = pytesseract.image_to_string(thresh, config=config)

        # Clean and validate
        cleaned = re.sub(r"[^A-Z0-9]", "", raw_text.upper())
        if PLATE_PATTERN.match(cleaned):
            return cleaned

        logger.debug(f"OCR result discarded (invalid format): '{cleaned}'")
        return None

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------
    def _save_plate_image(self, frame: np.ndarray, plate_text: str):
        """Save detected plate frame to disk for audit trail."""
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = SAVE_DIR / f"{plate_text}_{timestamp}.jpg"
        cv2.imwrite(str(filename), frame)
        logger.debug(f"Plate image saved: {filename}")
