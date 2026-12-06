"""Command line: ask a question, see the articles used and a grounded answer."""

from __future__ import annotations

import argparse
import json
import sys

from .answer import extractive_answer, llm_answer
from .index import Retriever


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="constitution-rag",
        description="اسأل عن الدستور المصري (٢٠١٤ المعدل ٢٠١٩) واسترجع المواد المستند إليها.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    ask = sub.add_parser("ask", help="اسأل سؤالاً واسترجع المواد ذات الصلة")
    ask.add_argument("question", help="السؤال بالعربية")
    ask.add_argument("--k", type=int, default=5, help="عدد المواد المسترجعة (افتراضي 5)")
    ask.add_argument("--json", action="store_true", help="إخراج النتيجة بصيغة JSON")
    ask.add_argument(
        "--llm",
        action="store_true",
        help="استخدم LLM لصياغة الإجابة (اختياري، يحتاج OPENAI_API_KEY)",
    )
    ask.add_argument(
        "--embeddings",
        action="store_true",
        help="أضف ترتيباً دلالياً محلياً (اختياري، يحتاج sentence-transformers)",
    )

    sub.add_parser("info", help="معلومات عن الفهرس")
    return p


def run_ask(args) -> int:
    retriever = Retriever(use_embeddings=args.embeddings)
    hits = retriever.search(args.question, k=args.k)
    answer = extractive_answer(args.question, hits)
    method = "extractive"
    if args.llm:
        phrased = llm_answer(args.question, hits)
        if phrased:
            answer, method = phrased, "llm"

    if args.json:
        print(
            json.dumps(
                {
                    "question": args.question,
                    "answer": answer,
                    "answer_method": method,
                    "citations": [a.article for a, _s in hits[:3]],
                    "retrieved": [
                        {
                            "article": a.article,
                            "mokarrar": a.mokarrar,
                            "chapter": a.chapter,
                            "score": round(s, 4),
                            "text": a.text,
                        }
                        for a, s in hits
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    print(f"السؤال: {args.question}")
    print()
    print("المواد المسترجعة:")
    for rank, (article, score) in enumerate(hits, start=1):
        chapter = f"  [{article.chapter}]" if article.chapter else ""
        print(f"  {rank}) {article.label}{chapter}  (score={score:.2f})")
        snippet = article.text.replace("\n", " ")
        print(f"     {snippet[:220]}{'...' if len(snippet) > 220 else ''}")
    print()
    print(f"الجواب ({'من LLM' if method == 'llm' else 'استخراجي'}): {answer}")
    print()
    print("المواد المستند إليها: " + "، ".join(a.label for a, _s in hits[:3]))
    return 0


def run_info() -> int:
    retriever = Retriever()
    articles = retriever.articles
    print(f"عدد المواد: {len(articles)}")
    print(f"أول مادة: {articles[0].label}، آخر مادة: {articles[-1].label}")
    print(f"المكرر: {[a.article for a in articles if a.mokarrar]}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "ask":
        return run_ask(args)
    if args.command == "info":
        return run_info()
    return 2


if __name__ == "__main__":
    sys.exit(main())
