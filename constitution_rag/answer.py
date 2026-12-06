"""Answer assembly: extractive by default, optional LLM phrasing."""

from __future__ import annotations

import json
import os
import urllib.request

from .index import Article
from .text import split_sentences, tokenize


def _score_sentence(sentence: str, q_tokens: set[str]) -> int:
    return len(q_tokens & set(tokenize(sentence)))


def extractive_answer(question: str, hits: list[tuple[Article, float]], max_sentences: int = 2) -> str:
    """Pick the sentence(s) of the best-matching article that overlap the question."""
    if not hits:
        return "\u0644\u0645 \u0623\u062c\u062f \u0645\u0627\u062f\u0629 \u0645\u0637\u0627\u0628\u0642\u0629 \u0641\u064a \u0627\u0644\u062f\u0633\u062a\u0648\u0631."
    q_tokens = set(tokenize(question))
    article, _score = hits[0]
    sentences = split_sentences(article.text)
    if not sentences:
        return article.text
    ranked = sorted(
        enumerate(sentences), key=lambda x: (-_score_sentence(x[1], q_tokens), x[0])
    )
    chosen = sorted(i for i, s in ranked[:max_sentences] if _score_sentence(s, q_tokens) > 0)
    if not chosen:
        chosen = [0]
    return " ".join(sentences[i] for i in chosen)


LLM_SYSTEM_PROMPT = (
    "\u0623\u0646\u062a \u0645\u0633\u0627\u0639\u062f \u064a\u062c\u064a\u0628 "
    "\u0639\u0646 \u0623\u0633\u0626\u0644\u0629 \u062d\u0648\u0644 "
    "\u062f\u0633\u062a\u0648\u0631 \u0645\u0635\u0631. "
    "\u0627\u0644\u0625\u062c\u0627\u0628\u0629 \u062a\u0643\u0648\u0646 "
    "\u0645\u0646 \u0627\u0644\u0645\u0648\u0627\u062f "
    "\u0627\u0644\u0645\u0639\u0637\u0627\u0629 \u0641\u0642\u0637\u060c "
    "\u0628\u062f\u0648\u0646 \u0623\u064a "
    "\u0645\u0639\u0644\u0648\u0645\u0629 \u0645\u0646 "
    "\u062e\u0627\u0631\u062c\u0647\u0627\u060c \u0648\u062a\u0630\u0643\u0631 "
    "\u0631\u0642\u0645 \u0627\u0644\u0645\u0627\u062f\u0629 "
    "\u0627\u0644\u0645\u0633\u062a\u0646\u062f \u0625\u0644\u064a\u0647\u0627. "
    "\u0625\u0630\u0627 \u0644\u0645 \u062a\u0643\u0646 "
    "\u0627\u0644\u0625\u062c\u0627\u0628\u0629 \u0641\u064a "
    "\u0627\u0644\u0645\u0648\u0627\u062f\u060c \u0642\u0644 "
    "\u0630\u0644\u0643 \u0628\u0648\u0636\u0648\u062d."
)


def llm_answer(question: str, hits: list[tuple[Article, float]]) -> str | None:
    """Optional: phrase an answer with an LLM, grounded in the retrieved articles.

    Returns None when no API key is configured or the call fails, so the caller
    can fall back to the extractive answer. Only OpenAI-compatible endpoints
    are used; nothing is sent anywhere unless OPENAI_API_KEY is set and the
    caller asked for --llm.
    """
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        return None
    passages = "\n\n".join(f"[{a.label}]\n{a.text}" for a, _s in hits[:3])
    body = {
        "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        "temperature": 0,
        "messages": [
            {"role": "system", "content": LLM_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"\u0627\u0644\u0645\u0648\u0627\u062f:\n{passages}\n\n\u0627\u0644\u0633\u0624\u0627\u0644: {question}",
            },
        ],
    }
    req = urllib.request.Request(
        os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1") + "/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"].strip()
    except Exception as exc:
        print(f"LLM call failed ({exc}); using the extractive answer instead")
        return None
