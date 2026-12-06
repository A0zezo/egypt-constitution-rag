# Source of the constitutional text

## What was used

- **URL:** https://www.constituteproject.org/constitution/Egypt_2019?lang=ar
- **Retrieved:** 2026-12-06
- **What it is:** the Arabic edition of the consolidated Constitution of the Arab Republic of Egypt, issued 2014 and amended by the referendum of April 2019, published by the Comparative Constitutions Project (Constitute) on constituteproject.org.

The page was saved and parsed by `scripts/build_corpus.py`. Article text is kept as published there. Three things were removed or rewritten, and nothing else:

1. The site's own topic annotations (`<div class="section-topic">`, e.g. "نوع الحكومة المفترض") were dropped. They are the site's classification, not constitutional text.
2. The page navigation that sits above the preamble was dropped; the preamble starts at "بسم الله الرحمن الرحيم".
3. Chapter headings were rewritten from the site's form "الباب الأول. الدولة" to "الباب الأول: الدولة" so the metadata reads like the official document. These headings are navigation, not article text.

Two obvious digitisation slips were corrected (both are a doubled letter, no wording changed):

| Article | As published | Corrected to |
| --- | --- | --- |
| 140 | `ييُنتخب` | `يُنتخب` |
| 192 | `القراارات` | `القرارات` |

The corrections are listed in `CORRECTIONS` inside `scripts/build_corpus.py`, and the build fails loudly if the expected string is not found.

## The official document it was checked against

The official consolidated text is published as a PDF by the House of Representatives (مجلس النواب, الأمانة العامة), April 2019:

- https://www.presidency.eg/media/46122/دستور-جمهورية-مصر-العربية-2019.pdf (114 pages)

That PDF was downloaded on 2026-12-06. Its embedded text layer is not usable as a source: the fonts map the Arabic lam-alef ligature in the wrong order, so the extraction turns "لا" into "ال" and "الأمة" into "األمة" throughout. Extracting the text properly would mean rewriting it, which is exactly what this project should not do to a legal document. The digitised edition above was therefore used for the text, and the official PDF for verification.

## What was verified

- **Completeness:** 257 article records: numbers 1 to 254, plus the three added in 2019 (150 مكرر، 241 مكرر، 244 مكرر). No gaps, no empty articles. Plus the preamble as a separate record.
- **2019 amendments present:** articles 102 (quarter of seats for women), 140 (six-year term, two consecutive terms), 150 مكرر (vice presidents), 241 مكرر (term of the sitting president), 244 مكرر, and the new Senate chapter, articles 248 to 254, all carry the amended text.
- **Against the official PDF:** every article's wording was compared to the PDF text layer by word overlap, and fifteen articles were read side by side in full (1, 2, 26, 101, 103, 114, 150, 150 مكرر, 167, 183, 199, 203, 241, 244, 254). The wording matches. Differences are orthographic only: the digitised edition writes "استثنائية" and "وفقاً" where the PDF has "استثنائية"/"وفقا ً", and it normalises some hamza forms.

## Known differences from the printed gazette

- Hamza and spelling variants: the digitised edition writes "الاعضاء" in article 199 where the PDF has "الأعضاء", and similar simplifications elsewhere. Word meaning is unaffected.
- Article 254 lists articles 103 to 137; both the digitised edition and the PDF text layer show a gap where 106 would be in that list. The original PDF layout could not be read with certainty at that point, so the text was left as published rather than guessed.
- The preamble is split under the site's topic headings. The text is complete; the split is not part of the constitution.

## Rebuilding

```bash
python scripts/build_corpus.py              # fetches the source URL
python scripts/build_corpus.py --html page.html   # or a saved copy
```

The script refuses to write the data files if the article count or numbering does not match the expected 257.
