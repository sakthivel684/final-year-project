"""
YOLOv8 Custom Training Script
──────────────────────────────
Trains a YOLOv8 model on a custom number-plate dataset.

Dataset Structure (YOLO format):
    dataset/
      images/
        train/  *.jpg
        val/    *.jpg
      labels/
        train/  *.txt
        val/    *.txt
      data.yaml

Usage:
    python train.py --epochs 50 --img 640 --batch 16
"""

import argparse
import logging
from pathlib import Path

from ultralytics import YOLO

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("trainer")


def train(epochs: int, img_size: int, batch: int, data_yaml: str, pretrained: str):
    """
    Fine-tune YOLOv8 on the number-plate dataset.

    Args:
        epochs     (int) : Number of training epochs
        img_size   (int) : Input image size (pixels)
        batch      (int) : Batch size
        data_yaml  (str) : Path to dataset YAML file
        pretrained (str) : Base YOLOv8 model (e.g. yolov8n.pt, yolov8s.pt)
    """
    if not Path(data_yaml).exists():
        logger.error(f"Dataset YAML not found: {data_yaml}")
        return

    logger.info(f"Loading base model: {pretrained}")
    model = YOLO(pretrained)

    logger.info(f"Starting training — Epochs: {epochs}, ImgSize: {img_size}, Batch: {batch}")
    results = model.train(
        data    = data_yaml,
        epochs  = epochs,
        imgsz   = img_size,
        batch   = batch,
        project = "training/runs",
        name    = "license_plate",
        device  = "cpu",   # Change to "0" if you have a GPU
        patience= 10,      # Early stopping if no improvement after 10 epochs
        save    = True,
        verbose = True,
    )

    logger.info("Training complete!")
    logger.info(f"Best model saved at: {results.save_dir}/weights/best.pt")
    logger.info("Copy best.pt to backend/models/best.pt to use it.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train YOLOv8 for number plate detection")
    parser.add_argument("--epochs",    type=int, default=50,          help="Training epochs")
    parser.add_argument("--img",       type=int, default=640,         help="Image size")
    parser.add_argument("--batch",     type=int, default=8,           help="Batch size")
    parser.add_argument("--data",      type=str, default="../dataset/data.yaml", help="Dataset YAML")
    parser.add_argument("--pretrained",type=str, default="yolov8n.pt",help="Base model weights")
    args = parser.parse_args()

    train(args.epochs, args.img, args.batch, args.data, args.pretrained)
