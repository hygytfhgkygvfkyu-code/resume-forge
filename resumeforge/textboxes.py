"""Text-box discovery and text-level editing that leaves formatting alone.

A resume built from floating text boxes stores each box twice (DrawingML +
VML fallback). Editing only one branch is the classic bug that makes a section
look empty in WPS, so every edit goes through :func:`sync_branches`.
"""
from __future__ import annotations

import copy
from typing import Iterator, List, Optional

from lxml import etree

from .ns import MC, W, q, w, XML_SPACE
from .shapes import Shape


def paragraph_text(p: etree._Element) -> str:
    return "".join(t.text or "" for t in p.iter(w("t")))


class TextBox:
    """A text box inside one shape, with paragraph-level editing helpers."""

    def __init__(self, shape: Shape):
        self.shape = shape
        self.content = shape.textbox

    @property
    def paragraphs(self) -> List[etree._Element]:
        if self.content is None:
            return []
        return self.content.findall(w("p"))

    @property
    def text(self) -> str:
        return "".join(paragraph_text(p) for p in self.paragraphs).strip()

    def matches(self, signature: str) -> bool:
        return signature in self.text

    def paragraph(self, index: int) -> etree._Element:
        return self.paragraphs[index]

    def set_text(self, index: int, text: str) -> bool:
        """Replace one paragraph's text, keeping the first run's formatting.

        Extra runs are dropped because the new text is a single styled unit; the
        first run keeps its ``rPr`` (font, size, colour, bold), so callers never
        have to restate formatting.
        """
        p = self.paragraph(index)
        runs = p.findall(w("r"))
        if not runs:
            return False
        nodes = list(runs[0].iter(w("t")))
        if not nodes:
            return False
        nodes[0].text = text
        if text != text.strip():
            nodes[0].set(XML_SPACE, "preserve")
        for extra in nodes[1:]:
            extra.text = ""
        for extra_run in runs[1:]:
            p.remove(extra_run)
        return True

    def signature(self) -> str:
        return self.text[:20]


def iter_textboxes(root: etree._Element) -> Iterator[TextBox]:
    from .shapes import iter_shapes

    for shape in iter_shapes(root):
        if shape.textbox is not None and shape.text:
            yield TextBox(shape)


def find_textbox(root: etree._Element, signature: str) -> Optional[TextBox]:
    for box in iter_textboxes(root):
        if box.matches(signature):
            return box
    return None


def sync_branches(root: etree._Element) -> int:
    """Copy each Choice branch's paragraphs into its VML fallback.

    Returns the number of shapes synchronised.
    """
    count = 0
    for alternate in root.iter(q(MC, "AlternateContent")):
        choice = alternate.find(q(MC, "Choice"))
        fallback = alternate.find(q(MC, "Fallback"))
        if choice is None or fallback is None:
            continue
        src = choice.find(f".//{w('txbxContent')}")
        dst = fallback.find(f".//{w('txbxContent')}")
        if src is None or dst is None:
            continue
        for p in list(dst.findall(w("p"))):
            dst.remove(p)
        for p in src.findall(w("p")):
            dst.append(copy.deepcopy(p))
        count += 1
    return count

