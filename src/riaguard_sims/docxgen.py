# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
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


def _png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    if data[1:4] != b"PNG":
        raise ValueError(f"{path} is not a PNG")
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def _image_paragraph(rel_id: str, name: str, cx: int, cy: int) -> str:
    return (
        "<w:p><w:r><w:drawing>"
        "<wp:inline distT=\"0\" distB=\"0\" distL=\"0\" distR=\"0\">"
        f"<wp:extent cx=\"{cx}\" cy=\"{cy}\"/>"
        "<wp:effectExtent l=\"0\" t=\"0\" r=\"0\" b=\"0\"/>"
        f"<wp:docPr id=\"{rel_id[3:]}\" name=\"{escape(name)}\"/>"
        "<wp:cNvGraphicFramePr>"
        "<a:graphicFrameLocks xmlns:a=\"http://schemas.openxmlformats.org/drawingml/2006/main\" noChangeAspect=\"1\"/>"
        "</wp:cNvGraphicFramePr>"
        "<a:graphic xmlns:a=\"http://schemas.openxmlformats.org/drawingml/2006/main\">"
        "<a:graphicData uri=\"http://schemas.openxmlformats.org/drawingml/2006/picture\">"
        "<pic:pic xmlns:pic=\"http://schemas.openxmlformats.org/drawingml/2006/picture\">"
        "<pic:nvPicPr>"
        f"<pic:cNvPr id=\"0\" name=\"{escape(name)}\"/>"
        "<pic:cNvPicPr/>"
        "</pic:nvPicPr>"
        "<pic:blipFill>"
        f"<a:blip r:embed=\"{rel_id}\"/>"
        "<a:stretch><a:fillRect/></a:stretch>"
        "</pic:blipFill>"
        "<pic:spPr><a:xfrm>"
        "<a:off x=\"0\" y=\"0\"/>"
        f"<a:ext cx=\"{cx}\" cy=\"{cy}\"/>"
        "</a:xfrm><a:prstGeom prst=\"rect\"><a:avLst/></a:prstGeom></pic:spPr>"
        "</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>"
    )


def markdown_to_document_xml(markdown: str, image_root: Path | None = None) -> tuple[str, list[tuple[str, Path]]]:
    body: list[str] = []
    images: list[tuple[str, Path]] = []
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
        if line.startswith("![") and "](" in line and line.endswith(")") and image_root is not None:
            alt, _, rest = line[2:].partition("](")
            rel = rest[:-1]
            image_path = (image_root / rel).resolve()
            width, height = _png_size(image_path)
            rel_id = f"rId{len(images) + 1}"
            images.append((rel_id, image_path))
            max_cx = 6_000_000
            cx = max_cx
            cy = max(1, int(max_cx * height / max(width, 1)))
            body.append(_image_paragraph(rel_id, alt or image_path.name, cx, cy))
            if alt:
                body.append(_paragraph(alt))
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
            body.append(_paragraph(line))
    if in_code and code_lines:
        body.append(_paragraph("\n".join(code_lines)))
    document = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        "<w:document xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\" "
        "xmlns:r=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships\" "
        "xmlns:wp=\"http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing\" "
        "xmlns:a=\"http://schemas.openxmlformats.org/drawingml/2006/main\" "
        "xmlns:pic=\"http://schemas.openxmlformats.org/drawingml/2006/picture\">"
        "<w:body>"
        + "".join(body)
        + "<w:sectPr><w:pgSz w:w=\"12240\" w:h=\"15840\"/>"
        "<w:pgMar w:top=\"1440\" w:right=\"1440\" w:bottom=\"1440\" w:left=\"1440\"/></w:sectPr>"
        "</w:body></w:document>"
    )
    return document, images


def markdown_to_docx(markdown: str, path: Path, image_root: Path | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    document, images = markdown_to_document_xml(markdown, image_root)
    overrides = ""
    rels = ""
    if images:
        overrides = '<Default Extension="png" ContentType="image/png"/>'
        rel_rows = []
        for rel_id, _image_path in images:
            rel_rows.append(
                f'<Relationship Id="{rel_id}" '
                'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
                f'Target="media/{rel_id}.png"/>'
            )
        rels = (
            "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
            "<Relationships xmlns=\"http://schemas.openxmlformats.org/package/2006/relationships\">"
            + "".join(rel_rows)
            + "</Relationships>"
        )
    content_types = _CONTENT_TYPES.replace(
        "<Default Extension=\"xml\" ContentType=\"application/xml\"/>",
        "<Default Extension=\"xml\" ContentType=\"application/xml\"/>" + overrides,
    )
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", _RELS)
        archive.writestr("word/document.xml", document)
        if rels:
            archive.writestr("word/_rels/document.xml.rels", rels)
            for rel_id, image_path in images:
                archive.write(image_path, f"word/media/{rel_id}.png")
