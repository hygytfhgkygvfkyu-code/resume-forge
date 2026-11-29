"""Validations that catch the failures a Word renderer would normally reveal.

Everything here is a rule the project learned the hard way:

* a shape appended straight to ``w:p`` instead of ``w:r`` is silently dropped by
  Word, so the whole section disappears;
* a Choice branch edited without its VML fallback shows old text in WPS;
* text that needs more lines than its box has spills over the next section;
* editing a paragraph that held two differently styled runs collapses it into
  one colour.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from lxml import etree

from .metrics import Measurer, first_run_size, left_indent, line_height
from .ns import A, MC, WPD, WPS, q, w
from .shapes import Shape, iter_shapes
from .textboxes import TextBox, paragraph_text

DEFAULT_INSET = 7.2


@dataclass
class Violation:
    kind: str
    where: str
    message: str

    def __str__(self) -> str:
        return f"[{self.kind}] {self.where}: {self.message}"


# ---------------------------------------------------------------- structure


def check_shapes_in_runs(root: etree._Element) -> List[Violation]:
    """Every AlternateContent must sit inside a run, or Word drops the shape."""
    problems = []
    for alternate in root.iter(q(MC, "AlternateContent")):
        if alternate.find(q(MC, "Choice")) is None:
            continue
        parent = alternate.getparent()
        if parent is None or parent.tag != w("r"):
            where = parent.tag.split("}")[-1] if parent is not None else "detached"
            problems.append(
                Violation(
                    "shape-not-in-run",
                    where,
                    "shape is a direct child of a paragraph/other node; Word ignores it",
                )
            )
    return problems


def check_branch_parity(root: etree._Element) -> List[Violation]:
    """Choice and Fallback must carry the same text."""
    problems = []
    for alternate in root.iter(q(MC, "AlternateContent")):
        choice = alternate.find(q(MC, "Choice"))
        fallback = alternate.find(q(MC, "Fallback"))
        if choice is None or fallback is None:
            continue
        a = "".join(t.text or "" for t in choice.iter(w("t"))).strip()
        b = "".join(t.text or "" for t in fallback.iter(w("t"))).strip()
        if a != b:
            problems.append(
                Violation(
                    "branch-mismatch",
                    a[:16] or "(empty)",
                    f"Choice says {a[:24]!r} but Fallback says {b[:24]!r}",
                )
            )
    return problems


# -------------------------------------------------------------------- fit


def box_lines(box: TextBox, measurer: Measurer) -> int:
    shape = box.shape
    insets = shape.insets
    usable = (shape.width or 0) - insets["left"] - insets["right"]
    total = 0
    for p in box.paragraphs:
        text = paragraph_text(p)
        if not text.strip():
            continue
        size = first_run_size(p)
        available = usable - left_indent(p)
        total += measurer.lines(text, size, available)
    return total


def check_fit(root: etree._Element, measurer: Optional[Measurer] = None) -> List[Violation]:
    """Every content box must be tall enough for the lines its text needs.

    Two kinds of shape are exempt because they cannot damage the layout:

    * ``spAutoFit`` shapes grow with their text;
    * short single-line labels (section titles) sit *above* their section, so
      overflowing their own frame by a few points is harmless and is how the
      source template was drawn.
    """
    measurer = measurer or Measurer()
    problems = []
    for box in _textboxes(root):
        shape = box.shape
        if shape.autofit == "spAutoFit":
            continue
        height = shape.height or 0
        insets = shape.insets
        lines = box_lines(box, measurer)
        if lines == 0:
            continue
        if lines <= 1 and height < 45:
            continue
        lh = max(line_height(p) for p in box.paragraphs if paragraph_text(p).strip())
        needed = lh * lines + insets["top"] + insets["bottom"]
        if needed > height + 0.5:
            problems.append(
                Violation(
                    "overflow",
                    box.signature(),
                    f"text needs {needed:.0f}pt but the box is {height:.0f}pt ({lines} lines)",
                )
            )
    return problems


def check_overlap(root: etree._Element) -> List[Violation]:
    """Content boxes (wide shapes) must not overlap vertically."""
    boxes = [s for s in iter_shapes(root) if s.textbox is not None and (s.width or 0) > 300]
    boxes.sort(key=lambda s: s.y or 0)
    problems = []
    for first, second in zip(boxes, boxes[1:]):
        bottom = (first.y or 0) + (first.height or 0)
        if bottom > (second.y or 0) + 0.5:
            problems.append(
                Violation(
                    "overlap",
                    first.text[:12],
                    f"box ends at {bottom:.1f}pt but the next one starts at {second.y:.1f}pt",
                )
            )
    return problems


def check_page_bounds(root: etree._Element, page_height: float = 842.0) -> List[Violation]:
    problems = []
    for shape in iter_shapes(root):
        if shape.y is None or shape.height is None:
            continue
        bottom = shape.y + shape.height
        if bottom > page_height + 0.5:
            problems.append(
                Violation("off-page", shape.text[:12] or "(decoration)",
                          f"bottom {bottom:.1f}pt exceeds page height {page_height}pt")
            )
    return problems


# -------------------------------------------------------------- formatting


def _style_fingerprint(box: TextBox):
    """Set of (size, colour, bold) used by the box's runs."""
    seen = set()
    for p in box.paragraphs:
        for run in p.findall(w("r")):
            rpr = run.find(w("rPr"))
            size = colour = bold = None
            if rpr is not None:
                sz = rpr.find(w("sz"))
                size = int(sz.get(w("val"))) / 2.0 if sz is not None and sz.get(w("val")) else None
                col = rpr.find(w("color"))
                colour = col.get(w("val")) if col is not None else None
                bold = rpr.find(w("b")) is not None
            seen.add((size, colour, bold))
    return seen


def check_style_collapse(before_root: etree._Element, after_root: etree._Element) -> List[Violation]:
    """An edited box must not lose a style it had (e.g. blue head + dark tail)."""
    before = list(_textboxes(before_root))
    after = list(_textboxes(after_root))
    problems = []
    for old, new in zip(before, after):
        was = _style_fingerprint(old)
        now = _style_fingerprint(new)
        if len(was) > 1 and len(now) < len(was):
            problems.append(
                Violation(
                    "style-collapsed",
                    new.signature(),
                    f"box had {len(was)} run styles, now {len(now)}; a two-tone line may have gone flat",
                )
            )
    return problems


# ----------------------------------------------------------------- helpers


def _textboxes(root: etree._Element):
    from .shapes import iter_shapes

    for shape in iter_shapes(root):
        if shape.textbox is not None and shape.text:
            yield TextBox(shape)


def run_all(root: etree._Element, measurer: Optional[Measurer] = None) -> List[Violation]:
    measurer = measurer or Measurer()
    problems: List[Violation] = []
    problems += check_shapes_in_runs(root)
    problems += check_branch_parity(root)
    problems += check_fit(root, measurer)
    problems += check_overlap(root)
    problems += check_page_bounds(root)
    return problems

