"""Text measurement with the real font, used to keep layouts from overflowing.

Word breaks lines with the actual glyph advances, so estimating with "characters
per line" drifts by 10-20% on mixed CJK/Latin text. Measuring with the installed
font (Pillow + the font file) makes the line count predictable.
"""
from __future__ import annotations

import math
import os
from functools import lru_cache
from typing import Optional

from lxml import etree

from .ns import w

CANDIDATE_FONTS = [
    r"C:\Windows\Fonts\msyh.ttc",          # Microsoft YaHei
    r"C:\Windows\Fonts\simsun.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
]


def default_font() -> Optional[str]:
    for path in CANDIDATE_FONTS:
        if os.path.exists(path):
            return path
    return None


class Measurer:
    """Measures string widths in points at a given font size."""

    def __init__(self, font_path: Optional[str] = None):
        self.font_path = font_path or default_font()
        self._cache = {}

    def _font(self, size: float):
        if self.font_path is None:
            return None
        key = round(size, 2)
        if key not in self._cache:
            from PIL import ImageFont

            self._cache[key] = ImageFont.truetype(self.font_path, int(round(size * 100)))
        return self._cache[key]

    def width(self, text: str, size: float) -> float:
        font = self._font(size)
        if font is None:  # no font available: fall back to a conservative estimate
            return sum(size if ord(ch) > 127 else size * 0.55 for ch in text)
        return font.getlength(text) / 100.0

    def lines(self, text: str, size: float, available: float) -> int:
        if not text or available <= 1:
            return 1
        return max(1, math.ceil(self.width(text, size) / available))


def first_run_size(p: etree._Element, default: float = 11.0) -> float:
    for run in p.findall(w("r")):
        rpr = run.find(w("rPr"))
        if rpr is None:
            continue
        sz = rpr.find(w("sz"))
        if sz is not None and sz.get(w("val")):
            return int(sz.get(w("val"))) / 2.0
    return default


def line_height(p: etree._Element, default_size: float = 11.0) -> float:
    """Exact line height in points, or 1.32em when the paragraph is not fixed."""
    ppr = p.find(w("pPr"))
    if ppr is not None:
        spacing = ppr.find(w("spacing"))
        if spacing is not None and spacing.get(w("lineRule")) == "exact":
            value = spacing.get(w("line"))
            if value:
                return int(value) / 20.0
    return first_run_size(p, default_size) * 1.32


def left_indent(p: etree._Element) -> float:
    ppr = p.find(w("pPr"))
    if ppr is None:
        return 0.0
    ind = ppr.find(w("ind"))
    if ind is None:
        return 0.0
    value = ind.get(w("left"))
    return int(value) / 20.0 if value else 0.0
