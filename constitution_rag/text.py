"""Arabic text normalisation, tokenisation and light stemming."""

from __future__ import annotations

import re
import unicodedata

# Harakat, tanwin, shadda, sukun, superscript alef, Quranic marks.
_DIACRITICS = re.compile("[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
_TATWEEL = "\u0640"

# Alef with hamza above/below, alef with madda, alef wasla -> bare alef.
_ALEF_FORMS = re.compile("[\u0623\u0625\u0622\u0671]")

# Word characters, minus Arabic punctuation (، ؛ ؟ ٪ ٫ ٬ ٭ ۔) and underscore.
_TOKEN = re.compile(r"[^\W\u060C\u061B\u061F\u066A-\u066D\u06D4_]+", re.UNICODE)

STOPWORDS = frozenset(
    """
    من في على عن الى إلى ان أن إن انه أنه انها أنها ما ماذا هل هو هي هم هما هن
    كان كانت كانوا يكون تكون التي الذي الذين اللاتي هذا هذه هؤلاء ذلك تلك
    مع او أو ثم قد لقد لا لم لن كل بعض بين عند بعد قبل حيث كما كذلك ايضا أيضا
    اي أي اية أية متى كيف كم لماذا اين أين هناك هنا وهو وهي وقد وكان فان فإن
    يا ايها أيها به بها له لها لهم فيه فيها منه منها عليه عليها اليه إليه
    ذلك تلك نفس غير سوى دون الا إلا لكن لكنه بل اما أما إذ اذ اذا إذا
    """.split()
)

# Definite article and its clitic forms, longest first.
_PREFIXES = ("وال", "بال", "كال", "فال", "لل", "ال")
# Common plural / pronoun / feminine endings, longest first.
_SUFFIXES = ("ها", "هم", "هن", "كم", "نا", "ون", "ين", "ات", "ان", "ه", "ي", "ا")


def normalize(text: str) -> str:
    """Normalise Arabic orthography so surface variants match each other.

    Removes diacritics and tatweel, unifies alef forms, alef maqsura and
    taa marbuta, and turns Arabic-Indic digits into ASCII digits.
    """
    t = unicodedata.normalize("NFKC", text)
    t = t.replace(_TATWEEL, "")
    t = _DIACRITICS.sub("", t)
    t = _ALEF_FORMS.sub("\u0627", t)
    t = t.replace("\u0649", "\u064a").replace("\u0629", "\u0647")
    t = re.sub("[\u0660-\u0669]", lambda m: str(ord(m.group()) - 0x0660), t)
    t = re.sub("[\u06F0-\u06F9]", lambda m: str(ord(m.group()) - 0x06F0), t)
    return t


def tokenize(text: str) -> list[str]:
    """Return normalised tokens, stopwords dropped."""
    tokens = _TOKEN.findall(normalize(text).lower())
    return [w for w in tokens if len(w) > 1 and w not in STOPWORDS]


def stem(token: str) -> str:
    """Very light Arabic stemmer: strip the article and one common ending.

    This is not a real morphological analyser. It exists so that "المجلس"
    matches "مجلس" and "عضوا" matches "عضو", which is where most of the
    recall loss on short questions comes from.
    """
    t = token
    for p in _PREFIXES:
        if t.startswith(p) and len(t) - len(p) >= 3:
            t = t[len(p):]
            break
    for s in _SUFFIXES:
        if t.endswith(s) and len(t) - len(s) >= 3:
            t = t[: -len(s)]
            break
    return t


def search_tokens(text: str) -> list[str]:
    """Tokens as used by the index: normalised, stopworded, lightly stemmed."""
    return [stem(w) for w in tokenize(text)]


def split_sentences(text: str) -> list[str]:
    """Crude sentence splitter for Arabic: newlines and . ؟ ! ؛"""
    parts = re.split(r"(?<=[\.\u061F!\u061B])\s+|\n+", text)
    return [p.strip() for p in parts if p.strip()]
