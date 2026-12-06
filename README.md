# نظام استرجاع وإجابة عن الدستور المصري

مشروع RAG صغير بيجاوب عن أسئلة في دستور جمهورية مصر العربية (الصادر 2014 والمعدل في 2019)، وبيجيب مع كل إجابة رقم المادة اللي استند إليها. مفيش API مدفوع ومفيش مفتاح مطلوب: كل حاجة بتشتغل أوفلاين بمكتبة بايثون القياسية.

## إيه اللي بيعمله

- بيقسّم نص الدستور لمقاطع، كل مقطع = مادة واحدة، ورقم المادة والديباجة والباب والفصل محفوظين كـ metadata.
- بيسترجع بـ BM25 على مستويين: على المادة كاملة، وعلى كل جملة جوّاها. نتيجة المادة = أعلى نتيجة جملة فيها + جزء صغير من نتيجة المادة كلها، فالمادة الطويلة مش بتتظلم لو جملة واحدة فيها هي اللي بترد على السؤال.
- تطبيع عربي خفيف قبل البحث: شيل التشكيل والتطويل، توحيد الألف والياء والتاء المربوطة، شيل "ال" وبعض اللواحق، وتحويل الأرقام العربية لأرقام إنجليزية.
- الإجابة نفسها **استخراجية**: بيختار الجملة (أو الجملتين) من المادة الأعلى ترتيبًا اللي فيها أكبر تقاطع مع كلمات السؤال، وبيعرضها مع رقم المادة. مفيش توليد كلام من برّه النص.
- اختياري: طبقة embeddings محلية بـ `sentence-transformers` بتتدمج مع BM25 بـ reciprocal rank fusion. متطفية افتراضيًا، ولو المكتبة أو الموديل مش موجود بيرجع لـ BM25 لوحده.
- اختياري: `--llm` بيخلي LLM يصيغ الإجابة من المواد المسترجعة فقط (بيحتاج `OPENAI_API_KEY`). من غير مفتاح، أو لو النداء فشل، بيرجع للإجابة الاستخراجية.

## المصدر

النص من النسخة العربية المُرقّمة للدستور المصري (2014 المعدل 2019) على مشروع الدساتير المقارنة:

- https://www.constituteproject.org/constitution/Egypt_2019?lang=ar
- تاريخ الاسترجاع: 2026-12-06

التفاصيل والتحقق والمصدر الرسمي اللي اتقارن بيه في [`data/SOURCE.md`](data/SOURCE.md).

## التشغيل

```bash
# مش محتاج تثبيت أي حاجة
python -m constitution_rag.cli ask "كم مدة ولاية رئيس الجمهورية؟" --k 3

# معلومات عن الفهرس
python -m constitution_rag.cli info

# إخراج JSON (للاستخدام من كود تاني)
python -m constitution_rag.cli ask "ما هو دين الدولة؟" --json

# طبقة الدلالة المحلية (اختياري)
pip install sentence-transformers
python -m constitution_rag.cli ask "مين اللي بيعلن الطوارئ؟" --embeddings

# صياغة بـ LLM (اختياري)
export OPENAI_API_KEY=...
python -m constitution_rag.cli ask "ما هي شروط الترشح للرئاسة؟" --llm
```

مثال من التشغيل الحقيقي (النص الكامل في [`demo.txt`](demo.txt)):

```
$ python -m constitution_rag.cli ask "ما مدة عضوية مجلس النواب؟" --k 3
السؤال: ما مدة عضوية مجلس النواب؟

المواد المسترجعة:
  1) المادة 106  [الباب الخامس: نظام الحكم > الفصل الأول: السلطة التشريعية (مجلس النواب)]  (score=14.02)
     مدة عضوية مجلس النواب خمس سنوات ميلادية، تبدأ من تاريخ أول اجتماع له. ويجرى انتخاب المجلس الجديد خلال الستين يوماً السابقة على انتهاء مدته
  ...

الجواب (استخراجي): مدة عضوية مجلس النواب خمس سنوات ميلادية، تبدأ من تاريخ أول اجتماع له.

المواد المستند إليها: المادة 106، المادة 252، المادة 110
```

## الاختبارات

```bash
python -m unittest discover -s tests     # 12 اختبار
python scripts/eval.py                   # 28 سؤال مكتوب بإيد، مع نسبة الإصابة
```

اختبارات الاسترجاع بتتأكد إن 16 سؤال معروف بيرجعوا المادة الصح في أول 3 نتائج. أرقام المواد المتوقعة كلها اتقرأت من نص الدستور نفسه قبل ما تتكتب، مش تخمين من السؤال.

نتيجة `scripts/eval.py` على 28 سؤال: **top-1 = 21/28، top-3 = 24/28**. الأسئلة اللي بتفشل محفوظة في نفس الملف، زي "من يعين رئيس مجلس الوزراء؟" (بيرجع 172 و174 بدل 146، لأن الدستور بيقول "يكلف" مش "يعين") و"ما هي سلطة المحكمة الدستورية العليا؟" (المادة 192 بتتكلم عن "الرقابة" و"الاختصاص"، مش كلمة "سلطة").

## اللي مش بيعمله كويس

- **مرادفات وصيغ تانية**: البحث لفظي، فسؤال بكلمة مختلفة عن كلمة الدستور ممكن يجيب مادة تانية أو مادة قريبة مش المطلوبة. الحل المتاح دلوقتي هو `--embeddings`، وهو اختياري ومش مفعّل افتراضيًا.
- **مفيش فهم قانوني**: المشروع بيسترجع ويقتبس، مش بيفسّر ولا بيستنتج حكم. اللي بيطلع جملة من المادة، مش رأي قانوني.
- **الجملة الاستخراجية مش دايمًا أفضل صياغة**: أحيانًا بيجيب جملتين من فقرتين مختلفتين، وأحيانًا الجملة اللي فيها كلمات السؤال مش أوضح جملة في المادة.
- **الإجابة استخراجية = اقتباس**: لو السؤال محتاج جمع معلومات من أكتر من مادة، الإجابة الاستخراجية هتكون ناقصة، والمواد المسترجعة هي اللي بتكمّل الصورة.
- **الديباجة مقطعة لمقاطع في المصدر المُرقّم**: النسخة اللي اعتمدنا عليها بتقسّم الديباجة بعناوين موضوعية من عندها؛ النص نفسه كامل، بس التقسيم مش من الدستور.

## الملفات

```
constitution_rag/       الكود (BM25، الفهرس، الإجابة، الـ CLI)
data/constitution.jsonl 258 سطر: الديباجة + 257 مادة، كل مادة بمعرفها وبابها
data/constitution.txt   نفس النص في صورة مقروءة
data/SOURCE.md          المصدر، تاريخ الاسترجاع، والتحقق
scripts/build_corpus.py بيبني ملفات الداتا من صفحة المصدر
scripts/eval.py         28 سؤال مع نسبة الإصابة
tests/                  اختبارات unittest
demo.txt                مخرجات حقيقية من الـ CLI
```

## الرخصة والاستخدام

نص الدستور وثيقة رسمية عامة. النسخة المُرقّمة اللي اعتمدنا عليها من موقع Constitute Project، فراجع شروط إعادة الاستخدام عندهم قبل أي نشر تجاري للنص. الكود في المشروع ده مفتوح للاستخدام والتعديل.

---

# Egyptian Constitution RAG

A small retrieval-augmented question answering system over the Constitution of the Arab Republic of Egypt (2014, as amended in 2019). It answers questions by retrieving the relevant articles and always shows the article numbers it used. No paid API, no API key: it runs offline on the Python standard library.

## What it does

- Chunks by article: one chunk per article, with the article number, the preamble flag and the chapter path kept as metadata.
- Retrieves with BM25 at two levels, whole article and individual sentence. An article's score is its best sentence score plus a small share of its whole-article score, so a long article is not penalised when one sentence answers the question.
- Light Arabic normalisation before matching: diacritics and tatweel removed, alef/yaa/taa-marbuta unified, the definite article and common endings stripped, Arabic-Indic digits converted.
- The answer is **extractive**: it quotes the sentence(s) of the top article that overlap the question, plus the article number. Nothing is generated outside the text.
- Optional local embeddings (`sentence-transformers`), fused with BM25 by reciprocal rank fusion. Off by default; if the package or model is missing it falls back to BM25.
- Optional `--llm` to phrase the final answer from the retrieved articles only (needs `OPENAI_API_KEY`). Without a key, or if the call fails, it falls back to the extractive answer.

## Source

Text: the Arabic digitised edition of the Egyptian Constitution (2014, amended 2019) published by the Comparative Constitutions Project on constituteproject.org, retrieved 2026-12-06:
https://www.constituteproject.org/constitution/Egypt_2019?lang=ar

How it was checked, and the official PDF it was compared against, are in [`data/SOURCE.md`](data/SOURCE.md).

## Running it

```bash
python -m constitution_rag.cli ask "كم مدة ولاية رئيس الجمهورية؟" --k 3
python -m constitution_rag.cli info
python -m constitution_rag.cli ask "ما هو دين الدولة؟" --json
```

Optional extras:

```bash
pip install sentence-transformers          # local embeddings
python -m constitution_rag.cli ask "..." --embeddings
export OPENAI_API_KEY=...                  # LLM phrasing
python -m constitution_rag.cli ask "..." --llm
```

Real captured output is in [`demo.txt`](demo.txt).

## Tests

```bash
python -m unittest discover -s tests   # 12 tests
python scripts/eval.py                 # 28 hand-written questions, hit rate
```

The retrieval tests check that 16 known questions put the right article in the top 3. Every expected article number was read in the corpus before it was written down.

`scripts/eval.py` on 28 questions: **top-1 21/28, top-3 24/28**. The misses are kept in that file on purpose, for example "من يعين رئيس مجلس الوزراء؟" (returns 172 and 174 instead of 146, because the constitution says "يكلف", not "يعين") and "ما هي سلطة المحكمة الدستورية العليا؟" (article 192 talks about "الرقابة" and "الاختصاص", not "سلطة").

## What it does not do well

- **Synonyms and paraphrases**: retrieval is lexical. A question worded differently from the constitution can retrieve a neighbouring article instead of the right one. The optional embeddings are the available mitigation, and they are off by default.
- **No legal reasoning**: it retrieves and quotes. It does not interpret, and its output is not legal advice.
- **Extractive answers are quotes**: sometimes it joins two sentences from different paragraphs, and sometimes the sentence that shares the most words with the question is not the clearest one in the article.
- **Multi-article questions**: an extractive answer covers one article; the retrieved list is what carries the rest.
- **Preamble segmentation**: the digitised source splits the preamble under its own topic headings. The text is complete; the split is not part of the constitution.

## Layout

```
constitution_rag/        code: BM25, index, answer, CLI
data/constitution.jsonl  preamble + 257 articles, each with number and chapter
data/constitution.txt    the same text, readable
data/SOURCE.md           provenance, retrieval date, verification
scripts/build_corpus.py  rebuilds the data files from the source page
scripts/eval.py          28 questions and the hit rate
tests/                   unittest suite
demo.txt                 real CLI output
```

## Licence

The constitutional text is an official public document. The digitised edition used here comes from Constitute Project; check their terms before redistributing the text commercially. The code is free to use and modify.
