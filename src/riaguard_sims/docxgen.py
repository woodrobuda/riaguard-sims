# Copyright 2026 Roy Woods
"""Build a .docx from a Markdown subset, using only the standard library."""

from __future__ import annotations

import zipfile
from pathlib import Path
from xml.sax.saxutils import escape


_CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>
"""

_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>
"""


def _paragraph(text: str, style: str | None = None) -> str:
    style_xml = f"<w:pPr><w:pStyle w:val=\"{style}\"/></w:pPr>" if style else ""
    # Preserve runs split by backticks as bold citations.
    runs = []
    parts = text.split("`")
    for i, part in enumerate(parts):
        if part == "":
            continue
        bold = "<w:b/>" if i % 2 == 1 else ""
        runs.append(
            "<w:r><w:rPr>"
            + bold
            + "</w:rPr><w:t xml:space=\"preserve\">"
            + escape(part)
            + "</w:t></w:r>"
        )
    if not runs:
        runs.append("<w:r><w:t></w:t></w:r>")
    return f"<w:p>{style_xml}{''.join(runs)}</w:p>"


def markdown_to_document_xml(markdown: str) -> str:
    body: list[str] = []
    in_code = False
    code_lines: list[str] = []
    for raw in markdown.splitlines():
        line = raw.rstrip()
        if line.startswith("```"):
            if in_code:
                body.append(_paragraph("\n".join(code_lines), None))
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code_lines.append(line)
            continue
        if not line.strip():
            continue
        if line.startswith("### "):
            body.append(_paragraph(line[4:], "Heading3"))
        elif line.startswith("## "):
            body.append(_paragraph(line[3:], "Heading2"))
        elif line.startswith("# "):
            body.append(_paragraph(line[2:], "Heading1"))
        elif line.startswith("- "):
            body.append(_paragraph("• " + line[2:]))
        else:
            # Numbered considerations stay as written.
            body.append(_paragraph(line))
    if in_code and code_lines:
        body.append(_paragraph("\n".join(code_lines)))
    document = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        "<w:document xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\">"
        "<w:body>"
        + "".join(body)
        + "<w:sectPr><w:pgSz w:w=\"12240\" w:h=\"15840\"/>"
        "<w:pgMar w:top=\"1440\" w:right=\"1440\" w:bottom=\"1440\" w:left=\"1440\"/></w:sectPr>"
        "</w:body></w:document>"
    )
    return document


def markdown_to_docx(markdown: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    document = markdown_to_document_xml(markdown)
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", _CONTENT_TYPES)
        archive.writestr("_rels/.rels", _RELS)
        archive.writestr("word/document.xml", document)
