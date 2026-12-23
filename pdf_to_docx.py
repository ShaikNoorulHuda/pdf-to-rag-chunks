"""Convert PDF files to editable Word (.docx) documents, one file or a whole folder.

Usage:
    python pdf_to_docx.py report.pdf                    # writes report.docx next to it
    python pdf_to_docx.py report.pdf -o out/report.docx
    python pdf_to_docx.py pdfs/ -o converted/           # every PDF in a folder
    python pdf_to_docx.py report.pdf --pages 1-3        # only some pages
"""
from __future__ import annotations

import argparse
from pathlib import Path

from pdf2docx import Converter


def parse_pages(spec: str | None) -> tuple[int, int | None]:
    """'1-3' -> (0, 3) as 0-based start and exclusive end; None -> all pages."""
    if not spec:
        return 0, None
    first, _, last = spec.partition("-")
    return int(first) - 1, int(last or first)


def convert(pdf: Path, docx: Path, pages: str | None = None) -> Path:
    docx.parent.mkdir(parents=True, exist_ok=True)
    start, end = parse_pages(pages)
    cv = Converter(str(pdf))
    try:
        cv.convert(str(docx), start=start, end=end)
    finally:
        cv.close()
    return docx


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=Path, help="a PDF file or a folder of PDFs")
    ap.add_argument("-o", "--output", type=Path, help="output .docx file, or folder when converting a folder")
    ap.add_argument("--pages", help="page range such as 2 or 1-3 (1-based)")
    args = ap.parse_args()

    if args.source.is_dir():
        out_dir = args.output or args.source
        pdfs = sorted(args.source.glob("*.pdf"))
        if not pdfs:
            raise SystemExit(f"No PDF files in {args.source}")
        for pdf in pdfs:
            print("converted:", convert(pdf, out_dir / f"{pdf.stem}.docx", args.pages))
    else:
        out = args.output or args.source.with_suffix(".docx")
        print("converted:", convert(args.source, out, args.pages))


if __name__ == "__main__":
    main()
