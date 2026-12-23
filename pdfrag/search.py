"""Dependency-free BM25 index, enough to sanity-check that chunks are retrievable before embedding."""
from __future__ import annotations

import math
import re
from collections import Counter

from .chunk import Chunk

TOKEN = re.compile(r"[a-z0-9]+")
STOP = set("the a an of and or to in on for is are was were be by with as at from that this it its".split())


def tokens(text: str) -> list[str]:
    return [t for t in TOKEN.findall(text.lower()) if t not in STOP]


class BM25:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.docs = [Counter(tokens(c.embed_text())) for c in chunks]
        self.lens = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.lens) / max(len(self.lens), 1)
        df = Counter(t for d in self.docs for t in d)
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query: str, k: int = 3) -> list[tuple[float, Chunk]]:
        q = tokens(query)
        scores = []
        for d, length, c in zip(self.docs, self.lens, self.chunks):
            s = sum(self.idf.get(t, 0) * d[t] * (self.k1 + 1) /
                    (d[t] + self.k1 * (1 - self.b + self.b * length / self.avg)) for t in q if t in d)
            scores.append((s, c))
        return sorted(scores, key=lambda x: -x[0])[:k]
