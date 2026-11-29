"""Read and write a .docx package while keeping every untouched part byte-identical."""
from __future__ import annotations

import zipfile

from lxml import etree

from .ns import DOCUMENT_PART, W, q


class Package:
    """A .docx opened for editing.

    Only ``word/document.xml`` is parsed; every other member is carried over
    untouched so a round-trip that edits nothing produces an identical package.
    """

    def __init__(self, path: str):
        self.path = path
        with zipfile.ZipFile(path) as src:
            self._members = [(info, src.read(info.filename)) for info in src.infolist()]
        payload = dict((info.filename, data) for info, data in self._members)
        if DOCUMENT_PART not in payload:
            raise ValueError(f"{path} has no {DOCUMENT_PART}")
        self.document = etree.fromstring(payload[DOCUMENT_PART])

    def save(self, out_path: str) -> None:
        xml = etree.tostring(
            self.document, xml_declaration=True, encoding="UTF-8", standalone=True
        )
        with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as out:
            for info, data in self._members:
                out.writestr(info, xml if info.filename == DOCUMENT_PART else data)

    @property
    def body(self):
        return self.document.find(q(W, "body"))

    def parts_identical_to(self, other: "Package") -> bool:
        """True when every part except document.xml matches byte for byte."""
        mine = {info.filename: data for info, data in self._members}
        theirs = {info.filename: data for info, data in other._members}
        if set(mine) != set(theirs):
            return False
        return all(mine[k] == theirs[k] for k in mine if k != DOCUMENT_PART)

