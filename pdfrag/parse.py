"""Turn a PDF into typed elements (heading / paragraph / table) with page numbers.

Headings are detected from font size relative to the body text; tables come from PyMuPDF's table finder
and are emitted as Markdown so an LLM can read rows and columns.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pymupdf


@dataclass
class Element:
    kind: str          # heading | paragraph | table
    text: str
    page: int          # 1-based
    level: int = 0     # heading level (1 = biggest)


def _inside(b, rects) -> bool:
    x0, y0, x1, y1 = b
    return any(x0 >= r.x0 - 2 and y0 >= r.y0 - 2 and x1 <= r.x1 + 2 and y1 <= r.y1 + 2 for r in rects)


def parse(path: str | Path) -> list[Element]:
    doc = pymupdf.open(path)
    blocks = []  # (page, bbox, text, size, bold)
    for pno, page in enumerate(doc, 1):
        tables = page.find_tables().tables
        rects = [pymupdf.Rect(t.bbox) for t in tables]
        for t in tables:
            blocks.append((pno, t.bbox, "TABLE::" + t.to_markdown().strip(), 0, False))
        for b in page.get_text("dict")["blocks"]:
            if b.get("type") != 0 or _inside(b["bbox"], rects):
                continue
            spans = [s for line in b["lines"] for s in line["spans"] if s["text"].strip()]
            if not spans:
                continue
            text = " ".join(" ".join(s["text"] for s in line["spans"]).strip() for line in b["lines"]).strip()
            size = max(s["size"] for s in spans)
            bold = all("bold" in s["font"].lower() or s["flags"] & 16 for s in spans)
            blocks.append((pno, b["bbox"], text, size, bold))
    doc.close()

    sizes = Counter(round(b[3], 1) for b in blocks if b[3] and len(b[2]) > 40)
    body = sizes.most_common(1)[0][0] if sizes else 10.0
    heading_sizes = sorted({round(b[3], 1) for b in blocks if b[3] >= body * 1.15}, reverse=True)

    out: list[Element] = []
    for pno, bbox, text, size, bold in sorted(blocks, key=lambda b: (b[0], b[1][1], b[1][0])):
        if text.startswith("TABLE::"):
            out.append(Element("table", text[7:], pno))
        elif round(size, 1) in heading_sizes and len(text) < 120:
            out.append(Element("heading", text, pno, heading_sizes.index(round(size, 1)) + 1))
        elif bold and len(text) < 80 and not text.endswith("."):
            out.append(Element("heading", text, pno, len(heading_sizes) + 1))
        else:
            out.append(Element("paragraph", text, pno))
    return out


def to_markdown(elements: list[Element]) -> str:
    parts = []
    for e in elements:
        if e.kind == "heading":
            parts.append("#" * min(e.level, 6) + " " + e.text)
        else:
            parts.append(e.text)
    return "\n\n".join(parts) + "\n"
