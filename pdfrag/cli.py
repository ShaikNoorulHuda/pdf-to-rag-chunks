"""PDF -> RAG-ready JSONL chunks (+ Markdown), with an optional retrieval check.

    python -m pdfrag.cli report.pdf                         # writes report.chunks.jsonl and report.md
    python -m pdfrag.cli report.pdf --max-tokens 200
    python -m pdfrag.cli report.pdf --query "what was the revenue in 2024?"
    python -m pdfrag.cli pdfs/                              # every PDF in a folder
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .chunk import chunk_elements
from .parse import parse, to_markdown
from .search import BM25


def process(pdf: Path, max_tokens: int, out_dir: Path | None = None):
    elements = parse(pdf)
    chunks = chunk_elements(elements, pdf.name, max_tokens)
    out = (out_dir or pdf.parent)
    out.mkdir(parents=True, exist_ok=True)
    with (out / f"{pdf.stem}.chunks.jsonl").open("w", encoding="utf-8") as fh:
        for c in chunks:
            fh.write(json.dumps(c.to_dict(), ensure_ascii=False) + "\n")
    (out / f"{pdf.stem}.md").write_text(to_markdown(elements), encoding="utf-8")
    tables = sum(c.kind == "table" for c in chunks)
    print(f"{pdf.name}: {len(elements)} elements -> {len(chunks)} chunks ({tables} tables)")
    return chunks


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=Path)
    ap.add_argument("-o", "--out", type=Path)
    ap.add_argument("--max-tokens", type=int, default=300)
    ap.add_argument("--query")
    args = ap.parse_args()
    pdfs = sorted(args.source.glob("*.pdf")) if args.source.is_dir() else [args.source]
    chunks = [c for p in pdfs for c in process(p, args.max_tokens, args.out)]
    if args.query:
        for score, c in BM25(chunks).search(args.query):
            print(f"\n[{score:.2f}] {c.source} p{c.pages} | {c.section}\n{c.text[:300]}")


if __name__ == "__main__":
    main()
