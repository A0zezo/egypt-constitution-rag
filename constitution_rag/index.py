"""Article index: BM25 over articles and passages, optional local embeddings."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

from .bm25 import BM25
from .text import search_tokens, split_sentences

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "data" / "constitution.jsonl"
DEFAULT_EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
PASSAGE_WEIGHT = 0.15


@dataclass
class Article:
    article: int
    mokarrar: bool
    chapter: str
    text: str

    @property
    def label(self) -> str:
        if self.article == 0:
            return "الديباجة"
        return f"المادة {self.article}" + (" مكرر" if self.mokarrar else "")


def load_articles(path: str | os.PathLike | None = None) -> list[Article]:
    path = Path(path) if path else DEFAULT_DATA
    articles = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            articles.append(
                Article(
                    article=row["article"],
                    mokarrar=row.get("mokarrar", False),
                    chapter=row.get("chapter", ""),
                    text=row["text"],
                )
            )
    return articles


class Retriever:
    """Hybrid lexical retrieval over article chunks.

    Two BM25 models are built: one over whole articles and one over the
    sentences inside them. An article's score is its best sentence score plus
    a small share of its whole-article score, so a long article is not
    punished for being long when one of its sentences answers the question.

    Embeddings are off by default: they need `sentence-transformers`
    installed and a model downloaded on first use. Nothing here calls a paid
    API.
    """

    def __init__(
        self,
        articles: list[Article] | None = None,
        use_embeddings: bool = False,
        embed_model: str | None = None,
    ):
        self.articles = articles if articles is not None else load_articles()
        self.doc_tokens = [search_tokens(a.text) for a in self.articles]
        self.doc_bm25 = BM25(self.doc_tokens)

        self.passage_owner: list[int] = []
        passage_texts: list[str] = []
        for idx, a in enumerate(self.articles):
            for sentence in split_sentences(a.text):
                if len(sentence) > 15:
                    self.passage_owner.append(idx)
                    passage_texts.append(sentence)
        self.passage_bm25 = BM25([search_tokens(p) for p in passage_texts])

        self.embed_model_name = embed_model or os.environ.get(
            "CONSTITUTION_EMBED_MODEL", DEFAULT_EMBED_MODEL
        )
        self.embeddings = None
        self._model = None
        self.embeddings_active = False
        if use_embeddings:
            self._init_embeddings()

    def _init_embeddings(self) -> None:
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore
        except ImportError:
            print(
                "embeddings requested but sentence-transformers is not installed; "
                "falling back to BM25 only"
            )
            return
        try:
            self._model = SentenceTransformer(self.embed_model_name)
            self.embeddings = self._model.encode(
                [a.text for a in self.articles], normalize_embeddings=True
            )
            self.embeddings_active = True
        except Exception as exc:  # model download failure, offline machine, ...
            print(f"embeddings unavailable ({exc}); falling back to BM25 only")
            self._model = None
            self.embeddings = None

    def _lexical_scores(self, query: str) -> list[tuple[int, float]]:
        q = search_tokens(query)
        if not q:
            return []
        doc_scores = [self.doc_bm25.score(q, i) for i in range(len(self.articles))]
        best_passage = [0.0] * len(self.articles)
        for pid, owner in enumerate(self.passage_owner):
            s = self.passage_bm25.score(q, pid)
            if s > best_passage[owner]:
                best_passage[owner] = s
        scored = [
            (i, best_passage[i] + PASSAGE_WEIGHT * doc_scores[i])
            for i in range(len(self.articles))
        ]
        scored = [s for s in scored if s[1] > 0]
        scored.sort(key=lambda x: (-x[1], x[0]))
        return scored

    def _dense_ranking(self, query: str, k: int) -> list[tuple[int, float]]:
        q = self._model.encode([query], normalize_embeddings=True)[0]
        sims = self.embeddings @ q
        order = sims.argsort()[::-1][:k]
        return [(int(i), float(sims[i])) for i in order]

    def search(self, query: str, k: int = 5) -> list[tuple[Article, float]]:
        lexical = self._lexical_scores(query)
        if not self.embeddings_active:
            return [(self.articles[i], s) for i, s in lexical[:k]]

        # Reciprocal rank fusion of the lexical ranking and the dense one.
        dense = self._dense_ranking(query, k=max(k, 10))
        fused: dict[int, float] = {}
        for rank, (i, _s) in enumerate(lexical[: max(k, 10)], start=1):
            fused[i] = fused.get(i, 0.0) + 1.0 / (60 + rank)
        for rank, (i, _s) in enumerate(dense, start=1):
            fused[i] = fused.get(i, 0.0) + 1.0 / (60 + rank)
        ranked = sorted(fused.items(), key=lambda x: -x[1])[:k]
        return [(self.articles[i], s) for i, s in ranked]
