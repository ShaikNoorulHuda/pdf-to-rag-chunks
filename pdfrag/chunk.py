"""Heading-aware chunking: chunks never cross a section boundary and carry their section path."""
from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field

from .parse import Element


def n_tokens(text: str) -> int:
    """Cheap token estimate (~0.75 words per token for English)."""
    return int(len(text.split()) / 0.75) + 1


@dataclass
class Chunk:
    id: str
    text: str
    source: str
    section: str
    pages: list[int] = field(default_factory=list)
    kind: str = "text"

    def to_dict(self) -> dict:
        return asdict(self)

    def embed_text(self) -> str:
        """What to embed: the section path gives the chunk context it would otherwise lose."""
        return f"{self.section}\n\n{self.text}" if self.section else self.text


def _id(source: str, section: str, text: str) -> str:
    return hashlib.sha1(f"{source}|{section}|{text}".encode()).hexdigest()[:12]


def _sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+", text) if s]


def chunk_elements(elements: list[Element], source: str, max_tokens: int = 300,
                   overlap_sentences: int = 1) -> list[Chunk]:
    chunks: list[Chunk] = []
    path: list[str] = []
    buf: list[str] = []
    pages: set[int] = set()

    def section() -> str:
        return " > ".join(path)

    def flush():
        if buf:
            text = " ".join(buf).strip()
            chunks.append(Chunk(_id(source, section(), text), text, source, section(), sorted(pages)))
        buf.clear()
        pages.clear()

    for el in elements:
        if el.kind == "heading":
            flush()
            path[:] = path[:el.level - 1] + [el.text]
        elif el.kind == "table":
            flush()
            chunks.append(Chunk(_id(source, section(), el.text), el.text, source, section(), [el.page], "table"))
        else:
            for sent in _sentences(el.text):
                if buf and n_tokens(" ".join(buf + [sent])) > max_tokens:
                    carry = buf[-overlap_sentences:] if overlap_sentences else []
                    flush()
                    buf.extend(carry)
                buf.append(sent)
                pages.add(el.page)
    flush()
    return chunks


def fixed_size_chunks(elements: list[Element], source: str, max_tokens: int = 300) -> list[Chunk]:
    """Naive baseline: concatenate everything and cut every N tokens (what many tutorials do)."""
    words = " ".join(e.text for e in elements).split()
    size = int(max_tokens * 0.75)
    return [Chunk(_id(source, "", " ".join(words[i:i + size])), " ".join(words[i:i + size]), source, "")
            for i in range(0, len(words), size)]
