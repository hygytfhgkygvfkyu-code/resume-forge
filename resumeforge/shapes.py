"""Geometry for anchored shapes: read positions, move vertically, resize.

Word stores a shape twice inside ``mc:AlternateContent``: a DrawingML branch
(``mc:Choice`` -> ``wp:anchor``) and a VML branch (``mc:Fallback`` -> ``v:rect``
/ ``v:shape`` with an inline ``style`` string). Both branches have to be moved,
otherwise Word and WPS disagree about where the shape sits.
"""
from __future__ import annotations

from typing import Iterator, Optional

from lxml import etree

from .ns import A, DEFAULT_INSET_PT, MC, V, WPD, WPS, q, w

EMU_PER_PT = 12700


class Shape:
    """One anchored shape, addressed through its AlternateContent wrapper."""

    def __init__(self, alternate: etree._Element):
        self.alternate = alternate
        self.choice = alternate.find(q(MC, "Choice"))
        self.fallback = alternate.find(q(MC, "Fallback"))
        self.anchor = self.choice.find(f".//{q(WPD, 'anchor')}") if self.choice is not None else None
        self.vml = None
        if self.fallback is not None:
            for tag in ("rect", "shape"):
                self.vml = self.fallback.find(f".//{q(V, tag)}")
                if self.vml is not None:
                    break

    # ---- identity -------------------------------------------------------
    @property
    def preset(self) -> Optional[str]:
        geom = self.choice.find(f".//{q(A, 'prstGeom')}") if self.choice is not None else None
        return geom.get("prst") if geom is not None else None

    @property
    def textbox(self) -> Optional[etree._Element]:
        if self.choice is None:
            return None
        return self.choice.find(f".//{q(WPS, 'wsp')}//{w('txbxContent')}")

    @property
    def text(self) -> str:
        if self.textbox is None:
            return ""
        return "".join(t.text or "" for t in self.textbox.iter(w("t"))).strip()

    # ---- text frame -----------------------------------------------------
    @property
    def body_pr(self):
        if self.choice is None:
            return None
        wsp = self.choice.find(f".//{q(WPS, 'wsp')}")
        return wsp.find(q(WPS, "bodyPr")) if wsp is not None else None

    @property
    def insets(self) -> dict:
        """Text insets in points; Word defaults to 0.1 inch on every side."""
        bp = self.body_pr

        def read(name: str) -> float:
            if bp is None:
                return DEFAULT_INSET_PT
            raw = bp.get(name)
            return int(raw) / EMU_PER_PT if raw else DEFAULT_INSET_PT

        return {side: read(name) for side, name in
                (("left", "lIns"), ("top", "tIns"), ("right", "rIns"), ("bottom", "bIns"))}

    @property
    def autofit(self) -> Optional[str]:
        bp = self.body_pr
        if bp is None:
            return None
        for tag in ("spAutoFit", "noAutofit", "normAutofit"):
            if bp.find(q(A, tag)) is not None:
                return tag
        return None

    # ---- geometry -------------------------------------------------------
    def _offset(self, axis: str) -> Optional[float]:
        if self.anchor is None:
            return None
        node = self.anchor.find(q(WPD, f"position{axis}"))
        if node is None:
            return None
        off = node.find(q(WPD, "posOffset"))
        return int(off.text) / EMU_PER_PT if off is not None else None

    @property
    def y(self) -> Optional[float]:
        return self._offset("V")

    @property
    def x(self) -> Optional[float]:
        return self._offset("H")

    @property
    def width(self) -> Optional[float]:
        if self.anchor is None:
            return None
        ext = self.anchor.find(q(WPD, "extent"))
        return int(ext.get("cx")) / EMU_PER_PT if ext is not None else None

    @property
    def height(self) -> Optional[float]:
        if self.anchor is None:
            return None
        ext = self.anchor.find(q(WPD, "extent"))
        return int(ext.get("cy")) / EMU_PER_PT if ext is not None else None

    def set_y(self, value: float) -> None:
        if self.anchor is not None:
            for pv in self.anchor.iter(q(WPD, "positionV")):
                off = pv.find(q(WPD, "posOffset"))
                if off is not None:
                    off.text = str(int(round(value * EMU_PER_PT)))
        self._set_style("margin-top", f"{value:g}pt")

    def set_height(self, value: float) -> None:
        if self.anchor is not None:
            ext = self.anchor.find(q(WPD, "extent"))
            if ext is not None:
                ext.set("cy", str(int(round(value * EMU_PER_PT))))
        self._set_style("height", f"{value:g}pt")

    def _set_style(self, prop: str, value: str) -> None:
        if self.vml is None:
            return
        style = self.vml.get("style") or ""
        parts = [f"{prop}:{value}" if d.startswith(f"{prop}:") else d for d in style.split(";")]
        self.vml.set("style", ";".join(parts))

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return (
            f"<Shape y={self.y} x={self.x} w={self.width} h={self.height} "
            f"preset={self.preset} text={self.text[:12]!r}>"
        )


def iter_shapes(root: etree._Element) -> Iterator[Shape]:
    for alternate in root.iter(q(MC, "AlternateContent")):
        if alternate.find(q(MC, "Choice")) is None:
            continue
        shape = Shape(alternate)
        if shape.anchor is not None:
            yield shape


def ancestor_paragraph(el: etree._Element) -> Optional[etree._Element]:
    node = el.getparent()
    while node is not None:
        if node.tag == w("p"):
            return node
        node = node.getparent()
    return None

