import json

from pdfrag.benchmark import SECTIONS, build_report, run
from pdfrag.chunk import chunk_elements, n_tokens
from pdfrag.cli import process
from pdfrag.parse import parse, to_markdown
from pdfrag.search import BM25


def report(tmp_path):
    pdf = tmp_path / "report.pdf"
    build_report(pdf)
    return pdf


def test_headings_and_table_are_detected(tmp_path):
    els = parse(report(tmp_path))
    headings = [e.text for e in els if e.kind == "heading"]
    assert "Annual Operating Review 2026" in headings
    assert all(title in headings for title, _, _ in SECTIONS)
    table = next(e for e in els if e.kind == "table")
    assert "Europe" in table.text and "|" in table.text


def test_chunks_respect_sections_and_size(tmp_path):
    chunks = chunk_elements(parse(report(tmp_path)), "report.pdf", max_tokens=80)
    assert all(c.section.startswith("Annual Operating Review 2026") for c in chunks)
    assert all(n_tokens(c.text) <= 80 + 40 for c in chunks if c.kind == "text")
    assert len({c.id for c in chunks}) == len(chunks)


def test_markdown_has_heading_levels(tmp_path):
    md = to_markdown(parse(report(tmp_path)))
    assert md.startswith("# Annual Operating Review 2026") and "## Customer churn" in md


def test_bm25_finds_the_right_section(tmp_path):
    chunks = chunk_elements(parse(report(tmp_path)), "report.pdf", max_tokens=120)
    top = BM25(chunks).search("which platform did the warehouse move to", 1)[0][1]
    assert top.section.endswith("Data platform migration")


def test_cli_writes_jsonl(tmp_path):
    pdf = report(tmp_path)
    process(pdf, 200)
    rows = [json.loads(l) for l in (tmp_path / "report.chunks.jsonl").read_text().splitlines()]
    assert rows and {"id", "text", "section", "pages", "kind"} <= rows[0].keys()


def test_benchmark_structured_not_worse():
    for r in run(sizes=(60, 120))["by_size"].values():
        s, f = r["structured"], r["fixed_size"]
        assert s["top1_has_full_answer"] >= f["top1_has_full_answer"]
        assert s["answers_split_across_chunks"] == 0 and s["chunks_mixing_sections"] == 0
