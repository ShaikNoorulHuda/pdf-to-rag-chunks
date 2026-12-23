# PDF to Word Converter

Converts PDF files into editable Word documents, keeping layout, tables and images.
Works on a single file, a page range, or a whole folder of PDFs.

## How it works

```mermaid
flowchart LR
    P["PDF file or folder"] --> C["pdf2docx Converter<br/>layout + table + image parsing"]
    C --> D["Editable .docx"]
    style C fill:#0b5d63,color:#fff,stroke:#08454a
```

## Tools and technology

| Area | Technology |
|---|---|
| Language | Python 3, `argparse` CLI |
| Conversion | [pdf2docx](https://github.com/ArtifexSoftware/pdf2docx) (built on PyMuPDF and python-docx) |

## Run

```bash
pip install -r requirements.txt
python pdf_to_docx.py report.pdf                 # writes report.docx
python pdf_to_docx.py report.pdf -o out/report.docx --pages 1-3
python pdf_to_docx.py pdfs/ -o converted/        # every PDF in a folder
```

For scanned (image-only) PDFs, use OCR instead: see
[adobe-pdf-ocr-export](https://github.com/ShaikNoorulHuda/adobe-pdf-ocr-export).

## Notes

The first version was named `pdf2docx.py`, the same name as the library it imports,
so Python imported the script itself and it could not run. The script is now
`pdf_to_docx.py`, with proper arguments instead of hard-coded paths.

## Author

**Noorulhuda Shaik**, AI Engineer · [LinkedIn](https://www.linkedin.com/in/nooruls) · [GitHub](https://github.com/ShaikNoorulHuda)
