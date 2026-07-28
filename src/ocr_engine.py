"""OCR engine using EasyOCR for local text detection."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

import easyocr
import numpy as np


@dataclass
class TextRegion:
    """A detected text region with bounding box and content."""

    bbox: List[Tuple[int, int]]  # four corner points [(x,y), ...]
    text: str
    confidence: float

    @property
    def bounds(self) -> Tuple[int, int, int, int]:
        """Return axis-aligned bounding box as (x_min, y_min, x_max, y_max)."""
        xs = [p[0] for p in self.bbox]
        ys = [p[1] for p in self.bbox]
        return int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))

    @property
    def width(self) -> int:
        x_min, _, x_max, _ = self.bounds
        return x_max - x_min

    @property
    def height(self) -> int:
        _, y_min, _, y_max = self.bounds
        return y_max - y_min


class OCREngine:
    """Wraps EasyOCR for local text recognition."""

    _instances: dict = {}

    def __init__(self, languages: Optional[List[str]] = None, gpu: bool = False):
        self.languages = languages or ["en"]
        self.gpu = gpu
        key = (tuple(self.languages), gpu)
        if key not in OCREngine._instances:
            OCREngine._instances[key] = easyocr.Reader(self.languages, gpu=gpu)
        self._reader = OCREngine._instances[key]

    def detect(self, image: np.ndarray, min_confidence: float = 0.3) -> List[TextRegion]:
        """Detect text regions in a BGR or RGB numpy image."""
        results = self._reader.readtext(image)
        regions: List[TextRegion] = []

        for bbox, text, confidence in results:
            if confidence < min_confidence:
                continue
            points = [(int(p[0]), int(p[1])) for p in bbox]
            cleaned = text.strip()
            if cleaned:
                regions.append(TextRegion(bbox=points, text=cleaned, confidence=confidence))

        return regions
