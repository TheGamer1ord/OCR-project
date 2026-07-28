"""Render translated text overlaid on detected OCR regions."""

from __future__ import annotations

import os
from typing import List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .ocr_engine import TextRegion


def _sample_background_color(
    image: np.ndarray, x_min: int, y_min: int, x_max: int, y_max: int
) -> Tuple[int, int, int]:
    """Sample median color inside a region for natural-looking fill."""
    h, w = image.shape[:2]
    x_min = max(0, x_min)
    y_min = max(0, y_min)
    x_max = min(w, x_max)
    y_max = min(h, y_max)

    if x_max <= x_min or y_max <= y_min:
        return (255, 255, 255)

    region = image[y_min:y_max, x_min:x_max]
    if region.size == 0:
        return (255, 255, 255)

    median = np.median(region.reshape(-1, region.shape[-1]), axis=0)
    return tuple(int(c) for c in median[:3])


def _find_font(size: int) -> ImageFont.FreeTypeFont:
    """Find a usable TrueType font on Windows/macOS/Linux."""
    candidates = [
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/msyh.ttc",  # Chinese
        "C:/Windows/Fonts/msgothic.ttc",  # Japanese
        "C:/Windows/Fonts/malgun.ttf",  # Korean
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for path in candidates:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _fit_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    max_width: int,
    max_height: int,
    min_size: int = 8,
    max_size: int = 72,
) -> ImageFont.FreeTypeFont:
    """Binary search for the largest font that fits the bounding box."""
    low, high = min_size, max_size
    best = _find_font(min_size)

    while low <= high:
        mid = (low + high) // 2
        font = _find_font(mid)
        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]

        if text_w <= max_width and text_h <= max_height:
            best = font
            low = mid + 1
        else:
            high = mid - 1

    return best


def _wrap_text(
    draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int
) -> List[str]:
    """Word-wrap text to fit within max_width."""
    words = text.split()
    if not words:
        return [text]

    lines: List[str] = []
    current = words[0]

    for word in words[1:]:
        test = f"{current} {word}"
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width:
            current = test
        else:
            lines.append(current)
            current = word

    lines.append(current)
    return lines


def render_overlay(
    image: np.ndarray,
    regions: List[TextRegion],
    translations: List[str],
    padding: int = 2,
    fill_opacity: float = 0.92,
) -> np.ndarray:
    """
    Cover original text regions and draw translated text on top.

    Args:
        image: BGR numpy array (OpenCV format)
        regions: Detected text regions
        translations: Translated strings (same order as regions)
        padding: Extra pixels around each text box
        fill_opacity: Background fill opacity (0-1)

    Returns:
        BGR numpy array with overlaid translations
    """
    if len(regions) != len(translations):
        raise ValueError("regions and translations must have the same length")

    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    pil_image = Image.fromarray(rgb)
    overlay = Image.new("RGBA", pil_image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    for region, translated in zip(regions, translations):
        x_min, y_min, x_max, y_max = region.bounds
        x_min = max(0, x_min - padding)
        y_min = max(0, y_min - padding)
        x_max = min(pil_image.width, x_max + padding)
        y_max = min(pil_image.height, y_max + padding)

        box_w = x_max - x_min
        box_h = y_max - y_min
        if box_w < 4 or box_h < 4:
            continue

        bg_color = _sample_background_color(image, x_min, y_min, x_max, y_max)
        alpha = int(255 * fill_opacity)
        draw.rectangle(
            [x_min, y_min, x_max, y_max],
            fill=(*bg_color, alpha),
        )

        font = _fit_font(draw, translated, box_w - 4, box_h - 4)
        lines = _wrap_text(draw, translated, font, box_w - 4)

        line_height = draw.textbbox((0, 0), "Ay", font=font)[3]
        total_h = len(lines) * line_height
        y_start = y_min + (box_h - total_h) // 2

        luminance = 0.299 * bg_color[0] + 0.587 * bg_color[1] + 0.114 * bg_color[2]
        text_color = (20, 20, 20, 255) if luminance > 128 else (240, 240, 240, 255)

        for i, line in enumerate(lines):
            bbox = draw.textbbox((0, 0), line, font=font)
            line_w = bbox[2] - bbox[0]
            x_text = x_min + (box_w - line_w) // 2
            y_text = y_start + i * line_height
            draw.text((x_text, y_text), line, font=font, fill=text_color)

    base = pil_image.convert("RGBA")
    combined = Image.alpha_composite(base, overlay)
    result = cv2.cvtColor(np.array(combined.convert("RGB")), cv2.COLOR_RGB2BGR)
    return result
