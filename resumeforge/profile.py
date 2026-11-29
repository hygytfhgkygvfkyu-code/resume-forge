"""Template profiles: the measured facts a layout-preserving edit needs.

A profile records, for one .docx template, where every text box sits, how tall
it is, its line height and how many characters fit per line. Edits are planned
against the profile instead of being guessed, which is what makes the same
engine work on a different template after one ``inspect`` run.
"""
from __future__ import annotations

import json
from typing import Dict, List, Optional

from lxml import etree

from .metrics import Measurer, first_run_size, left_indent, line_height
from .ns import W, q, w
from .package import Package
from .shapes import iter_shapes
from .textboxes import TextBox, paragraph_text

DEFAULT_INSET = 7.2


def page_size(package: Package) -> Dict[str, float]:
    sect = package.document.find(f".//{q(W, 'sectPr')}/{q(W, 'pgSz')}")
    if sect is None:
        return {"width": 595.3, "height": 841.9}  # A4 in points
    return {
        "width": int(sect.get(q(W, "w"), 11906)) / 20.0,
        "height": int(sect.get(q(W, "h"), 16838)) / 20.0,
    }


def build(package: Package, measurer: Optional[Measurer] = None) -> Dict:
    measurer = measurer or Measurer()
    boxes: List[Dict] = []
    for shape in iter_shapes(package.document):
        if shape.textbox is None or not shape.text.strip():
            continue
        box = TextBox(shape)
        paragraphs = [p for p in box.paragraphs if paragraph_text(p).strip()]
        if not paragraphs:
            continue
        height_pt = shape.height or 0.0
        lh = max(line_height(p) for p in paragraphs)
        usable_w = (shape.width or 0.0) - 2 * DEFAULT_INSET
        size = first_run_size(paragraphs[0])
        boxes.append(
            {
                "signature": box.signature(),
                "x": round(shape.x or 0, 1),
                "y": round(shape.y or 0, 1),
                "width": round(shape.width or 0, 1),
                "height": round(height_pt, 1),
                "line_height": round(lh, 1),
                "inset": DEFAULT_INSET,
                "lines_fit": round((height_pt - 2 * DEFAULT_INSET) / lh, 2) if lh else None,
                "paragraphs": len(box.paragraphs),
                "font_size": size,
                "capacity_cjk": int(usable_w / size) if size else None,
            }
        )
    return {
        "source": package.path,
        "page": page_size(package),
        "inset": DEFAULT_INSET,
        "boxes": boxes,
    }


def dump(profile: Dict, path: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(profile, handle, ensure_ascii=False, indent=2)


def load(path: str) -> Dict:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def budget(profile: Dict, signature: str) -> Optional[Dict]:
    for box in profile.get("boxes", []):
        if signature in box.get("signature", ""):
            return box
    return None

