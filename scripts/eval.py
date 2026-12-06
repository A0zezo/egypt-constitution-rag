"""Run the hand-written question set and print the hit rate at k=1 and k=3.

Every expected article was read in data/constitution.jsonl before being
written down here. The misses are kept in the list on purpose: they are the
honest picture of where lexical retrieval breaks (synonyms such as
سلطة/اختصاص, and different phrasings of the same question).

    python scripts/eval.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from constitution_rag.index import Retriever  # noqa: E402

QUESTIONS = [
    ("كم عدد أعضاء مجلس النواب؟", 102),
    ("كم مدة ولاية رئيس الجمهورية؟", 140),
    ("ما هو دين الدولة؟", 2),
    ("ما مدة عضوية مجلس النواب؟", 106),
    ("ما هي شروط الترشح لعضوية مجلس الشيوخ؟", 251),
    ("من يتولى سلطة التشريع؟", 101),
    ("هل التعذيب جريمة؟", 52),
    ("ما هي حرية العقيدة؟", 64),
    ("كم عدد أعضاء مجلس الشيوخ؟", 250),
    ("ما هو مقر مجلس النواب؟", 114),
    ("ما هي سلطة المحكمة الدستورية العليا؟", 192),
    ("هل يجوز توقيع عقوبة على شخص إلا بناء على قانون؟", 95),
    ("من يعلن حالة الطوارئ؟", 154),
    ("ما هي حقوق الطفل؟", 80),
    ("ما هو حق التعليم؟", 19),
    ("هل الرعاية الصحية حق؟", 18),
    ("من يكلف رئيس مجلس الوزراء؟", 146),
    ("ما هي مدة الرئاسة؟", 140),
    ("من يحق له الترشح للرئاسة؟", 141),
    ("ما هي شروط الترشح لمنصب رئيس الجمهورية؟", 141),
    ("ما هي اختصاصات مجلس الشيوخ؟", 248),
    ("ما هي مدة عضوية مجلس الشيوخ؟", 250),
    ("هل حرية العقيدة مطلقة؟", 64),
    ("ما هي اختصاصات المحكمة الدستورية العليا؟", 192),
    ("من يعين رئيس مجلس الوزراء؟", 146),
    ("ما هو سن الترشح لعضوية مجلس النواب؟", 102),
    ("هل يجوز الجمع بين عضوية مجلس النواب ومجلس الشيوخ؟", 252),
    ("ما هي مدة رئاسة رئيس الجمهورية؟", 140),
]


def main() -> int:
    retriever = Retriever()
    top1 = top3 = 0
    for question, expected in QUESTIONS:
        got = [a.article for a, _s in retriever.search(question, k=3)]
        hit1 = bool(got) and got[0] == expected
        hit3 = expected in got
        top1 += hit1
        top3 += hit3
        print(f"{'OK ' if hit3 else 'MISS'}  {question}  | expected {expected} | got {got}")
    n = len(QUESTIONS)
    print(f"\ntop-1 {top1}/{n}  top-3 {top3}/{n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
