"""Retrieval tests: known questions must surface the right article.

Every expected article number below was checked by hand against the text in
data/constitution.jsonl, not guessed from the question.
"""

import unittest

from constitution_rag.index import Retriever, load_articles


class TestCorpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.articles = load_articles()

    def test_article_count_and_numbering(self):
        numbered = [a for a in self.articles if a.article > 0]
        self.assertEqual(len(numbered), 257)  # 254 articles + 3 "مكرر"
        plain = sorted(a.article for a in numbered if not a.mokarrar)
        self.assertEqual(plain, list(range(1, 255)))
        self.assertEqual(sorted(a.article for a in numbered if a.mokarrar), [150, 241, 244])

    def test_no_empty_articles(self):
        self.assertTrue(all(a.text.strip() for a in self.articles))

    def test_known_text(self):
        by_num = {(a.article, a.mokarrar): a for a in self.articles}
        self.assertIn("جمهورية مصر العربية دولة ذات سيادة", by_num[(1, False)].text)
        self.assertIn("أربعمائة وخمسين", by_num[(102, False)].text)
        self.assertIn("مجلس الشيوخ", by_num[(248, False)].text)


class TestRetrieval(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.retriever = Retriever()

    CASES = [
        ("كم مدة ولاية رئيس الجمهورية؟", 140),
        ("ما هو دين الدولة؟", 2),
        ("ما مدة عضوية مجلس النواب؟", 106),
        ("ما هي شروط الترشح لعضوية مجلس الشيوخ؟", 251),
        ("من يتولى سلطة التشريع؟", 101),
        ("هل التعذيب جريمة؟", 52),
        ("كم عدد أعضاء مجلس الشيوخ؟", 250),
        ("من يعلن حالة الطوارئ؟", 154),
        ("هل الرعاية الصحية حق؟", 18),
        ("ما هي شروط الترشح لمنصب رئيس الجمهورية؟", 141),
        ("ما هو مقر مجلس النواب؟", 114),
        ("من يكلف رئيس مجلس الوزراء؟", 146),
        ("كم عدد أعضاء مجلس النواب؟", 102),
        ("هل حرية العقيدة مطلقة؟", 64),
        ("ما هي مدة عضوية مجلس الشيوخ؟", 250),
        ("هل يجوز الجمع بين عضوية مجلس النواب ومجلس الشيوخ؟", 252),
    ]

    def test_known_questions(self):
        for question, expected in self.CASES:
            with self.subTest(question=question):
                hits = self.retriever.search(question, k=3)
                found = [a.article for a, _score in hits]
                self.assertIn(
                    expected,
                    found,
                    f"{question!r} did not retrieve article {expected}; got {found}",
                )

    def test_ranks_are_ordered(self):
        hits = self.retriever.search("كم مدة ولاية رئيس الجمهورية؟", k=5)
        scores = [s for _a, s in hits]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_unrelated_question_returns_nothing_ranked(self):
        hits = self.retriever.search("zzzz qqqq", k=3)
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
