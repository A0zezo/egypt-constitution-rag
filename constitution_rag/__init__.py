"""Retrieval-augmented question answering over the Egyptian Constitution."""

from .answer import extractive_answer, llm_answer
from .index import Article, Retriever, load_articles
from .text import normalize, tokenize

__all__ = [
    "Article",
    "Retriever",
    "load_articles",
    "normalize",
    "tokenize",
    "extractive_answer",
    "llm_answer",
]
__version__ = "0.1.0"
