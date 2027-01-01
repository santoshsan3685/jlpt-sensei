---
name: jlpt-question-writer
description: Write or review original JLPT-style practice questions (N5–N2) for vocabulary, kanji, grammar or reading, as JSON matching schema.json, then validate with validate.py. Use when generating question-bank content, fixtures, or eval items.
---

# JLPT question writer

## Output
A JSON array of items matching `schema.json` (same folder). One item per question.

## Rules
1. **Level discipline.** Use only vocabulary, kanji and grammar at or below the target level in the
   question stem and options. The tested point itself must be at the target level.
   **Kanji:** use only kanji at or below the target level in stems, passages and options, and never
   test a kanji above it. Write everything else in hiragana (N5: すき, てがみ, あに). Wrong spellings
   in `orthography` options are the one exception. `validate.py` enforces this with its own list.
2. **Real exam formats.** Pick one `format` per item:
   - `kanji_reading` — choose the reading of an underlined kanji word
   - `orthography` — choose the kanji for a kana word
   - `context_vocab` — choose the word that fits the blank
   - `paraphrase` — choose the sentence closest in meaning
   - `grammar_form` — choose the grammar form that fits the blank
   - `sentence_order` — order 4 fragments; the item asks for the ★ position
   - `reading_short` — a short original passage (≤ 200 chars for N5/N4) + one question
3. **Exactly 4 options**, all plausible, all distinct, one unambiguously correct.
   Distractors should reflect real learner mistakes (particle confusion, wrong conjugation,
   similar-looking kanji, similar meaning).
4. **Original content only.** Never reuse textbook sentences, dialogues, scenarios or character
   names. Invent your own names and situations (everyday life, work, travel in Japan).
5. **Explanation** (English, 1–3 sentences): why the answer is right and why the most tempting
   distractor is wrong. Add one extra example sentence in `extra_example` (Japanese + English).
6. Provide `reading_kana` for every Japanese string containing kanji in the stem.
7. Tag `grammar_point` (e.g. `〜てもいいです`) or `vocab_target` so items can be linked to the
   curriculum and to learner mistakes.

## Steps
1. Read the target level, section, format and topic from the request.
2. Draft the items.
3. Save to a temp file and run: `python .claude/skills/jlpt-question-writer/validate.py <file>`
4. Fix every error it reports and re-run until it passes.
5. Self-check each item: "Is there exactly one correct answer even for a native speaker?"
   Drop items where the answer is debatable.
