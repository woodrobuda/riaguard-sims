# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Write a text-and-image PDF with the standard library and Pillow.

Chart images are embedded as JPEG. Text is Helvetica, uncompressed, so a test
can find a formatted number in the file bytes.
"""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image


def _escape(text: str) -> str:
    cleaned = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return cleaned.encode("latin-1", "replace").decode("latin-1")


def _wrap(text: str, width: int) -> list[str]:
    if text.startswith("|") or len(text) <= width:
        return [text]
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = word if not current else current + " " + word
        if len(trial) <= width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


def _jpeg(path: Path, max_px: int = 1400) -> tuple[bytes, int, int]:
    image = Image.open(path).convert("RGB")
    if max(image.size) > max_px:
        image.thumbnail((max_px, max_px))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=85)
    return buffer.getvalue(), image.size[0], image.size[1]


class _Pdf:
    def __init__(self) -> None:
        self.objects: list[bytes] = []

    def add(self, body: bytes) -> int:
        self.objects.append(body)
        return len(self.objects)

    def build(self) -> bytes:
        out = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for number, body in enumerate(self.objects, start=1):
            offsets.append(len(out))
            out.extend(f"{number} 0 obj\n".encode("ascii"))
            out.extend(body)
            out.extend(b"\nendobj\n")
        xref = len(out)
        out.extend(f"xref\n0 {len(self.objects) + 1}\n".encode("ascii"))
        out.extend(b"0000000000 65535 f \n")
        for offset in offsets[1:]:
            out.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
        out.extend(
            f"trailer\n<< /Size {len(self.objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref}\n%%EOF\n".encode("ascii")
        )
        return bytes(out)


def write_pdf(markdown: str, path: Path, image_root: Path | None = None) -> None:
    pdf = _Pdf()
    font_id = pdf.add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    page_ids: list[int] = []
    # Placeholder slots filled after pages exist. Catalog is object 1, pages is object 2.
    # We already added the font as object 1. Rebuild with reserved ids.
    # Simpler: font is object 1, pages are collected, then catalog and page tree are written
    # last and the catalog points at the page tree. Readers accept a non-first catalog
    # if the trailer Root points at it.
    content_parts: list[str] = []
    image_refs: list[tuple[str, int]] = []
    y = 740
    page_number = 0

    def flush() -> None:
        nonlocal content_parts, image_refs, y, page_number
        if not content_parts and not image_refs:
            return
        stream = "\n".join(content_parts).encode("latin-1", "replace")
        contents_id = pdf.add(b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream")
        resources = f"/Font << /F1 {font_id} 0 R >>"
        if image_refs:
            xobjects = " ".join(f"/{name} {obj_id} 0 R" for name, obj_id in image_refs)
            resources += f" /XObject << {xobjects} >>"
        page_id = pdf.add(
            (
                "<< /Type /Page /Parent PAGES 0 R /MediaBox [0 0 612 792] "
                f"/Contents {contents_id} 0 R /Resources << {resources} >> >>"
            ).encode("ascii")
        )
        page_ids.append(page_id)
        content_parts = []
        image_refs = []
        y = 740
        page_number += 1

    def ensure(height: int) -> None:
        nonlocal y
        if y - height < 54:
            flush()

    def text_line(line: str, size: int) -> None:
        nonlocal y
        ensure(size + 4)
        content_parts.append(
            f"BT /F1 {size} Tf 54 {y} Td ({_escape(line)}) Tj ET"
        )
        y -= size + 4

    for raw in markdown.splitlines():
        line = raw.rstrip()
        if not line.strip():
            y -= 8
            continue
        if line.startswith("![") and "](" in line and line.endswith(")") and image_root is not None:
            _alt, _, rest = line[2:].partition("](")
            image_path = image_root / rest[:-1]
            flush()
            blob, width_px, height_px = _jpeg(image_path)
            image_id = pdf.add(
                b"<< /Type /XObject /Subtype /Image /Width "
                + str(width_px).encode("ascii")
                + b" /Height "
                + str(height_px).encode("ascii")
                + b" /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length "
                + str(len(blob)).encode("ascii")
                + b" >>\nstream\n"
                + blob
                + b"\nendstream"
            )
            draw_w = 504
            draw_h = draw_w * height_px / width_px
            if draw_h > 640:
                draw_h = 640
                draw_w = draw_h * width_px / height_px
            name = f"Im{image_id}"
            image_refs.append((name, image_id))
            content_parts.append(
                f"q {draw_w:.2f} 0 0 {draw_h:.2f} 54 {720 - draw_h:.2f} cm /{name} Do Q"
            )
            y = 720 - draw_h - 16
            if _alt:
                text_line(_alt, 10)
            flush()
            continue
        size = 11
        plain = line
        if line.startswith("### "):
            plain, size = line[4:], 12
        elif line.startswith("## "):
            plain, size = line[3:], 13
        elif line.startswith("# "):
            plain, size = line[2:], 16
        elif line.startswith("- "):
            plain = "- " + line[2:]
        for piece in _wrap(plain, 110 if plain.startswith("|") else 92):
            text_line(piece, 8 if plain.startswith("|") else size)
    flush()

    kids = " ".join(f"{page_id} 0 R" for page_id in page_ids)
    pages_id = pdf.add(f"<< /Type /Pages /Count {len(page_ids)} /Kids [{kids}] >>".encode("ascii"))
    catalog_id = pdf.add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("ascii"))
    # Rewrite Parent placeholders now that the page tree id is known.
    pdf.objects = [
        obj.replace(b"/Parent PAGES 0 R", f"/Parent {pages_id} 0 R".encode("ascii"))
        for obj in pdf.objects
    ]
    raw = pdf.build()
    # Trailer root must be the catalog. build() always says Root 1 0 R, but the
    # catalog was added last. Patch the trailer.
    raw = raw.replace(b"/Root 1 0 R", f"/Root {catalog_id} 0 R".encode("ascii"), 1)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
