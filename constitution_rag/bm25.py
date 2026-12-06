"""Okapi BM25, written from scratch so the retriever needs no dependencies."""

from __future__ import annotations

import math
from collections import Counter


class BM25:
    def __init__(self, documents: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.documents = documents
        self.doc_len = [len(d) for d in documents]
        self.avg_len = (sum(self.doc_len) / len(documents)) if documents else 0.0
        self.term_freqs = [Counter(d) for d in documents]
        df: Counter = Counter()
        for tf in self.term_freqs:
            df.update(tf.keys())
        n = len(documents)
        # BM25 idf with the +0.5 smoothing; always positive.
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def score(self, query_tokens: list[str], doc_id: int) -> float:
        tf = self.term_freqs[doc_id]
        dl = self.doc_len[doc_id] or 1
        score = 0.0
        for term in query_tokens:
            f = tf.get(term)
            if not f:
                continue
            idf = self.idf.get(term, 0.0)
            denom = f + self.k1 * (1 - self.b + self.b * dl / (self.avg_len or 1))
            score += idf * (f * (self.k1 + 1)) / denom
        return score

    def search(self, query_tokens: list[str], k: int = 5) -> list[tuple[int, float]]:
        scored = [(i, self.score(query_tokens, i)) for i in range(len(self.documents))]
        scored = [s for s in scored if s[1] > 0]
        scored.sort(key=lambda x: (-x[1], x[0]))
        return scored[:k]
