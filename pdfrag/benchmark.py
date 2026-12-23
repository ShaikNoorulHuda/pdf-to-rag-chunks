"""Does structure-aware chunking retrieve better than fixed-size chunking?

Builds a multi-section PDF report (with tables) whose facts are known, asks one question per fact,
and measures how often the correct section's chunk is ranked first (BM25, same index for both).

    python -m pdfrag.benchmark
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pymupdf

from .chunk import chunk_elements, fixed_size_chunks
from .parse import parse
from .search import BM25

FILLER = ("The team reviewed progress against the plan with stakeholders across the business. "
          "Delivery followed the agreed governance process and risks were tracked weekly. "
          "Further detail is available in the appendix and the supporting dashboards. ")

SECTIONS = [
    ("Revenue performance", "Group revenue grew to 412 million pounds, driven by subscription renewals in Europe.",
     "How much did group revenue grow to?"),
    ("Customer churn", "Monthly churn fell to 1.8 percent after the onboarding redesign and proactive support calls.",
     "What happened to monthly churn after the onboarding redesign?"),
    ("Data platform migration", "The warehouse moved from on-premise servers to Snowflake, cutting query latency by 63 percent.",
     "Which platform did the warehouse move to?"),
    ("Security incidents", "Two phishing incidents were contained within four hours and no customer data was exposed.",
     "How quickly were the phishing incidents contained?"),
    ("Hiring plan", "Engineering will add 35 roles next year, mostly machine learning and platform engineers.",
     "How many engineering roles will be added next year?"),
    ("Carbon footprint", "Scope 2 emissions dropped by 22 percent after switching both data centres to renewable power.",
     "By how much did scope 2 emissions drop?"),
    ("Pricing changes", "The premium tier price rose from 49 to 59 pounds per seat with a new annual discount.",
     "What is the new premium tier price per seat?"),
    ("Model governance", "Every production model now has a model card, drift alerts and a named accountable owner.",
     "What does every production model now have?"),
]
TABLE = [["Region", "Revenue (m)", "Growth"], ["UK", "180", "9%"], ["Europe", "152", "14%"], ["North America", "80", "6%"]]


def build_report(path: Path) -> None:
    doc = pymupdf.open()
    page, y = doc.new_page(), 60
    page.insert_text((60, y), "Annual Operating Review 2026", fontsize=20, fontname="hebo")
    y += 40
    for i, (title, fact, _) in enumerate(SECTIONS):
        if y > 640:
            page, y = doc.new_page(), 60
        page.insert_text((60, y), title, fontsize=14, fontname="hebo")
        y += 12
        body = FILLER + fact + " " + FILLER
        rect = pymupdf.Rect(60, y, 540, y + 150)
        page.insert_textbox(rect, body, fontsize=10, fontname="helv")
        y += 150
        if i == 0:  # a real table under revenue
            x0, cw, rh = 60, 160, 18
            for r, row in enumerate(TABLE):
                for c, cell in enumerate(row):
                    cell_rect = pymupdf.Rect(x0 + c * cw, y + r * rh, x0 + (c + 1) * cw, y + (r + 1) * rh)
                    page.draw_rect(cell_rect, color=(0, 0, 0), width=0.6)
                    page.insert_text((cell_rect.x0 + 4, cell_rect.y1 - 5), cell, fontsize=9, fontname="helv")
            y += rh * len(TABLE) + 24
    doc.save(path)


def hit_rate(chunks, check) -> float:
    index = BM25(chunks)
    hits = sum(check(index.search(q, 1)[0][1], fact) for _, fact, q in SECTIONS)
    return round(hits / len(SECTIONS), 3)


def _quality(chunks) -> dict:
    whole = lambda c, fact: fact in " ".join(c.text.split())          # complete answer sentence in top chunk
    split = sum(not any(fact in " ".join(c.text.split()) for c in chunks) for _, fact, _ in SECTIONS)
    titles = [t for t, _, _ in SECTIONS]
    mixed = sum(sum(t in c.text or c.section.endswith(t) for t in titles) > 1 or
                sum(f[:30] in c.text for _, f, _ in SECTIONS) > 1 for c in chunks)
    return {"chunks": len(chunks), "top1_has_full_answer": hit_rate(chunks, whole),
            "answers_split_across_chunks": split, "chunks_mixing_sections": mixed,
            "chunks_with_section_path": sum(bool(c.section) for c in chunks)}


def run(sizes=(60, 90, 120, 200)) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        pdf = Path(tmp) / "report.pdf"
        build_report(pdf)
        elements = parse(pdf)
    tables = [e for e in elements if e.kind == "table"]
    result = {"elements": len(elements), "headings_found": sum(e.kind == "heading" for e in elements),
              "tables_found": len(tables), "table_markdown": tables[0].text if tables else None, "by_size": {}}
    for size in sizes:
        result["by_size"][size] = {
            "structured": _quality(chunk_elements(elements, "report.pdf", size)),
            "fixed_size": _quality(fixed_size_chunks(elements, "report.pdf", size)),
        }
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
