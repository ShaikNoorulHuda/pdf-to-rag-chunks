# PDF to RAG-Ready Chunks

Turns PDFs into **clean, structure-aware chunks for retrieval-augmented generation**. It finds
headings from font sizes, extracts tables as Markdown, keeps page numbers, and splits text so that
**no chunk ever crosses a section boundary**. Every chunk carries its section path (for example
`Annual Review > Revenue performance`), so an embedding model knows what the chunk is about.

This replaces my 2024 PDF-to-Word converter. Today the reason to parse a PDF is usually to feed an
LLM, and chunk quality decides RAG quality more than the choice of vector database.

## Architecture

```mermaid
flowchart LR
    P["PDF"] --> S["Layout parse<br/>PyMuPDF spans · font sizes"]
    S --> H["Headings<br/>size vs body text"]
    S --> T["Tables<br/>find_tables → Markdown"]
    S --> X["Paragraphs<br/>+ page numbers"]
    H --> C["Heading-aware chunker<br/>token budget · sentence overlap"]
    T --> C
    X --> C
    C --> J[("chunks.jsonl<br/>id · text · section · pages · kind")]
    C --> M["document.md"]
    J --> B["BM25 check<br/>before you embed"]
    style C fill:#0b5d63,color:#fff,stroke:#08454a
```

## Results

`python -m pdfrag.benchmark` builds an 8-section report with a table and 8 known facts, asks one
question per fact, and retrieves with the same BM25 index for both chunkers.

| Chunk size (tokens) | Chunker | Top-1 chunk holds the full answer | Answers cut in half | Chunks mixing sections |
|---|---|---|---|---|
| 60 | **Heading-aware** | **100%** | **0** | **0** |
| 60 | Fixed-size | 62.5% | 3 | 0 |
| 90 | **Heading-aware** | **100%** | **0** | **0** |
| 90 | Fixed-size | 75% | 2 | 0 |
| 120 | Heading-aware | 100% | 0 | 0 |
| 120 | Fixed-size | 100% | 0 | 0 |
| 200 | **Heading-aware** | **100%** | **0** | **0** |
| 200 | Fixed-size | 87.5% | 1 | 4 |

Fixed-size chunking only works when the cut points happen to line up (120 here). Heading-aware
chunking is robust at every size. It also found all 9 headings and turned the revenue table into
Markdown (`|Region|Revenue (m)|Growth|`), which LLMs read far better than flattened table text.

## Tools and technology

| Area | Technology |
|---|---|
| PDF parsing | PyMuPDF: span-level font sizes and flags, `find_tables()` → Markdown |
| Chunking | Heading-aware sectioning, token-budget splits on sentence boundaries, sentence overlap, stable SHA-1 chunk IDs |
| Output | JSONL ready for any vector DB (Chroma, pgvector, Qdrant, OpenSearch), plus a Markdown rendering |
| Retrieval check | Pure-Python BM25 to sanity-check retrievability before paying for embeddings |
| Evaluation | Synthetic report benchmark: full-answer hit@1, split answers, mixed-section chunks over chunk sizes |
| Testing | pytest: heading/table detection, section integrity, token budget, unique IDs, CLI output, benchmark |

## Run

```bash
pip install -r requirements.txt
python -m pdfrag.cli report.pdf                          # report.chunks.jsonl + report.md
python -m pdfrag.cli report.pdf --query "what was revenue in 2024?"
python -m pdfrag.cli pdfs/ -o out/ --max-tokens 250      # whole folder
python -m pdfrag.benchmark
pytest
```

Each JSONL row looks like: `{"id": "3f9c…", "text": "…", "source": "report.pdf", "section": "Annual
Review > Revenue performance", "pages": [1], "kind": "text"}`. Embed `section + text` (see
`Chunk.embed_text()`).

## Limits and next steps

Scanned PDFs need OCR first (e.g. `ocrmypdf`). Multi-column layouts follow PyMuPDF's reading order.
Next: a hybrid BM25 + embedding retrieval benchmark, and a comparison with Docling/Unstructured on public PDFs.

## Author

**Noorulhuda Shaik**, AI Engineer · [LinkedIn](https://www.linkedin.com/in/nooruls) · [GitHub](https://github.com/ShaikNoorulHuda)
