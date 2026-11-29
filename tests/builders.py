"""Builders for the tiny XML trees the tests need (no .docx fixtures, no PII)."""
from __future__ import annotations

from lxml import etree

NS = (
    'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
    'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
    'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" '
    'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:v="urn:schemas-microsoft-com:vml"'
)


def paragraph(text: str, size: float = 11.0, colour: str = "071D28",
              bold: bool = False, line: int = 380) -> str:
    bold_xml = "<w:b/>" if bold else ""
    return (
        f'<w:p><w:pPr><w:spacing w:line="{line}" w:lineRule="exact"/></w:pPr>'
        "<w:r><w:rPr>"
        '<w:rFonts w:ascii="微软雅黑" w:eastAsia="微软雅黑" w:hAnsi="微软雅黑"/>'
        f'<w:color w:val="{colour}"/>{bold_xml}'
        f'<w:sz w:val="{int(size * 2)}"/></w:rPr>'
        f"<w:t>{text}</w:t></w:r></w:p>"
    )


def textbox_content(paragraphs: list[str]) -> str:
    return "<w:txbxContent>" + "".join(paragraphs) + "</w:txbxContent>"


def alternate(choice_paras: list[str], fallback_paras: list[str] | None = None,
              y: float = 100.0, width: float = 521.9, height: float = 71.4) -> str:
    fallback_paras = fallback_paras if fallback_paras is not None else choice_paras
    return f"""
<mc:AlternateContent {NS}>
  <mc:Choice Requires="wps">
    <w:drawing>
      <wp:anchor>
        <wp:extent cx="{int(width * 12700)}" cy="{int(height * 12700)}"/>
        <wp:positionH relativeFrom="column"><wp:posOffset>{int(-20.8 * 12700)}</wp:posOffset></wp:positionH>
        <wp:positionV relativeFrom="paragraph"><wp:posOffset>{int(y * 12700)}</wp:posOffset></wp:positionV>
        <a:graphic><a:graphicData>
          <wps:wsp>
            <wps:spPr><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></wps:spPr>
            <wps:txbx>{textbox_content(choice_paras)}</wps:txbx>
            <wps:bodyPr wrap="square"><a:noAutofit/></wps:bodyPr>
          </wps:wsp>
        </a:graphicData></a:graphic>
      </wp:anchor>
    </w:drawing>
  </mc:Choice>
  <mc:Fallback>
    <w:pict>
      <v:rect style="position:absolute;margin-top:{y:g}pt;height:{height:g}pt;width:{width:g}pt">
        <v:textbox>{textbox_content(fallback_paras)}</v:textbox>
      </v:rect>
    </w:pict>
  </mc:Fallback>
</mc:AlternateContent>
"""


def body_with(shape_xml: str, in_run: bool = True) -> etree._Element:
    """A document body holding one shape, either validly inside a run or not."""
    inner = f"<w:r>{shape_xml}</w:r>" if in_run else shape_xml
    xml = f"<w:body {NS}>{'<w:p>'}{inner}{'</w:p>'}</w:body>"
    return etree.fromstring(xml)


def two_tone_paragraph(head: str, tail: str) -> str:
    return (
        '<w:p><w:pPr><w:spacing w:line="380" w:lineRule="exact"/></w:pPr>'
        '<w:r><w:rPr><w:color w:val="64779A"/><w:b/><w:sz w:val="22"/></w:rPr>'
        f"<w:t>{head}</w:t></w:r>"
        '<w:r><w:rPr><w:color w:val="071D28"/><w:sz w:val="22"/></w:rPr>'
        f"<w:t>{tail}</w:t></w:r></w:p>"
    )

