"""Unit tests for the BM25 implementation and the text helpers."""

import unittest

from constitution_rag.bm25 import BM25
from constitution_rag.text import normalize, search_tokens, tokenize


class TestBM25(unittest.TestCase):
    def setUp(self):
        self.docs = [
            ["cat", "sat", "mat"],
            ["dog", "sat", "log"],
            ["cat", "cat", "cat"],
        ]
        self.bm25 = BM25(self.docs)

    def test_exact_term_ranks_first(self):
        hits = self.bm25.search(["cat"], k=3)
        self.assertEqual(hits[0][0], 2)  # the document full of "cat"

    def test_no_match_scores_zero(self):
        self.assertEqual(self.bm25.search(["zebra"], k=3), [])

    def test_idf_is_positive(self):
        self.assertTrue(all(v > 0 for v in self.bm25.idf.values()))


class TestText(unittest.TestCase):
    def test_normalize_unifies_alef_and_digits(self):
        self.assertEqual(normalize("أحمد"), "احمد")
        self.assertEqual(normalize("إبراهيم"), "ابراهيم")
        self.assertEqual(normalize("١٢٣"), "123")

    def test_stemming_strips_article_and_ending(self):
        self.assertIn("مجلس", search_tokens("المجلس"))
        self.assertIn("عضو", search_tokens("عضوا"))

    def test_stopwords_removed(self):
        self.assertEqual(tokenize("ما هو دين الدولة"), ["دين", "الدوله"])


if __name__ == "__main__":
    unittest.main()
