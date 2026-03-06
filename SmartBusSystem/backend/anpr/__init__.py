# backend/anpr/__init__.py
# Makes the anpr folder a Python package
from .detector import ANPRDetector

__all__ = ["ANPRDetector"]
