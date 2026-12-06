"""Build data/constitution.jsonl and data/constitution.txt from the source page.

Usage:
    python scripts/build_corpus.py                 # fetch the source URL
    python scripts/build_corpus.py --html page.html   # use a saved copy

The source page is the Arabic edition of the consolidated Egyptian
Constitution (2014, as amended by the April 2019 referendum) published by the
Comparative Constitutions Project on constituteproject.org. Article text is
kept exactly as published there; only the site's own topic annotations
(<div class="section-topic">) are dropped, and the structural headings are
rewritten from "الباب الأول. الدولة" to "الباب الأول: الدولة".
"""

from __future__ import annotations

import argparse
import html
import json
import re
import urllib.request
from pathlib import Path

SOURCE_URL = "https://www.constituteproject.org/constitution/Egypt_2019?lang=ar"
RETRIEVED = "2026-12-06"
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

ITEM = re.compile(r'<(?:p class="content"|li)[^>]*>(.*?)</(?:p|li)>', re.S)

# Two obvious digitisation slips in the source page: a doubled letter at the
# start of article 140 and inside article 192. Corrected here, listed in
# data/SOURCE.md. No other character of the text is touched.
CORRECTIONS = [
    (140, "\u064a\u064a\u064f\u0646\u062a\u062e\u0628", "\u064a\u064f\u0646\u062a\u062e\u0628"),
    (192, "\u0627\u0644\u0642\u0631\u0627\u0627\u0631\u0627\u062a", "\u0627\u0644\u0642\u0631\u0627\u0631\u0627\u062a"),
]


def block_text(fragment: str) -> str:
    out = []
    for raw in ITEM.findall(fragment):
        t = html.unescape(re.sub("<[^>]+>", "", raw))
        t = re.sub(r"[ \t\u00a0]+", " ", t)
        t = re.sub(r"\s*\n\s*", " ", t).strip()
        if t:
            out.append(t)
    return "\n".join(out)


def heading(raw: str) -> str:
    t = html.unescape(re.sub("<[^>]+>", "", raw)).strip()
    return re.sub(r"^(\S+ \S+)\.\s+", r"\1: ", t)


def parse(page: str) -> tuple[str, list[dict]]:
    page = re.sub(r'<div class="section-topic">.*?</div>', "", page, flags=re.S)
    parts = re.split(r'<h3 class="depth-(\d)">(.*?)</h3>', page, flags=re.S)
    preamble = block_text(parts[0])
    # The page's navigation bar is captured with the preamble; the preamble
    # itself starts at the basmala. Drop anything before it.
    start = preamble.find("بسم الله الرحمن الرحيم")
    if start > 0:
        preamble = preamble[start:]
    preamble = "\n".join(
        line for line in preamble.split("\n") if "[[getTranslation" not in line
    )
    articles: list[dict] = []
    path: list[str] = []
    for i in range(1, len(parts), 3):
        depth = int(parts[i])
        title = heading(parts[i + 1])
        body = parts[i + 2]
        if title.startswith("المادة"):
            m = re.match(r"المادة\s*([0-9]+)\s*(?:\((مكرر[اً]*)\))?", title)
            if not m:
                continue
            articles.append(
                {
                    "article": int(m.group(1)),
                    "mokarrar": bool(m.group(2)),
                    "chapter": " > ".join(path),
                    "text": block_text(body),
                }
            )
        elif depth == 0:
            path = [title]
        elif depth == 1:
            path = (path[:1] if path else []) + [title]
        else:
            path = (path[:2] if len(path) >= 2 else path) + [title]
    return preamble, articles


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", help="path to a saved copy of the source page")
    args = ap.parse_args()

    if args.html:
        page = Path(args.html).read_text(encoding="utf-8", errors="replace")
    else:
        req = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "Mozilla/5.0"})
        page = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")

    preamble, articles = parse(page)
    for art, wrong, right in CORRECTIONS:
        for a in articles:
            if a["article"] == art and not a["mokarrar"]:
                if wrong not in a["text"]:
                    raise SystemExit(f"expected {wrong!r} in article {art} to correct it")
                a["text"] = a["text"].replace(wrong, right)
    nums = [a["article"] for a in articles if not a["mokarrar"]]
    missing = [n for n in range(1, 255) if n not in set(nums)]
    if missing or len(articles) != 257 or not preamble:
        raise SystemExit(f"unexpected corpus shape: {len(articles)} articles, missing {missing}")

    DATA.mkdir(exist_ok=True)
    with open(DATA / "constitution.jsonl", "w", encoding="utf-8") as fh:
        fh.write(
            json.dumps(
                {"article": 0, "mokarrar": False, "chapter": "الديباجة", "text": preamble},
                ensure_ascii=False,
            )
            + "\n"
        )
        for a in articles:
            fh.write(json.dumps(a, ensure_ascii=False) + "\n")

    with open(DATA / "constitution.txt", "w", encoding="utf-8") as fh:
        fh.write("دستور جمهورية مصر العربية\n")
        fh.write("الصادر عام 2014 والمعدل في 2019\n")
        fh.write(f"المصدر: {SOURCE_URL}\n")
        fh.write(f"تاريخ الاسترجاع: {RETRIEVED}\n")
        fh.write("\n" + "=" * 60 + "\n\n")
        fh.write("الديباجة\n\n" + preamble + "\n")
        chapter = None
        for a in articles:
            if a["chapter"] != chapter:
                chapter = a["chapter"]
                fh.write("\n" + "=" * 60 + "\n" + chapter + "\n" + "=" * 60 + "\n")
            title = f"المادة {a['article']}" + (" مكرر" if a["mokarrar"] else "")
            fh.write(f"\n{title}\n{a['text']}\n")

    print(f"wrote {len(articles)} articles + preamble; source {SOURCE_URL}")


if __name__ == "__main__":
    main()
