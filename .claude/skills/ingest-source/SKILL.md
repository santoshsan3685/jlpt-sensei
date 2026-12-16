---
name: ingest-source
description: Ingest a reference document (text PDF, scanned PDF, image, or open dataset) into structured grammar/vocab notes and pgvector chunks for RAG. Use when adding new source material to the knowledge base.
---

# Ingest a source

## Decide the path
- **Open dataset (JMdict, KANJIDIC, Tatoeba)** → `backend/ingest/open_data.py`. Public. Store rows
  in `vocab` / `kanji` / `examples` tables. Record attribution in `data/open/LICENSES.md`.
- **Private reference (textbook you own)** → file must live in `data/private/` (gitignored).
  Output is used ONLY as retrieval context for generation and level-checking. Never shown to
  users, never committed, never copied into generated items.

## Steps (private PDFs / scans)
1. Split the PDF into page images (`pdftoppm -r 150`).
2. Text layer present? Use it. No text layer (scan)? Send page images to Claude (vision / PDF
   support) with `backend/app/prompts/extract_page.md` and get structured JSON:
   `{lesson, grammar_points[], vocab[], notes}` — validated with Pydantic.
3. Create two kinds of index entries:
   - **text chunks** (one per grammar point / vocab group) → Voyage text embeddings (512 dims)
   - **page images** → Voyage multimodal embeddings, so visual pages stay searchable
4. Store with metadata: `source_id, visibility='private', level, lesson, kind, page`.
5. Write extracted plain text to `data/private/extracted/<source>.txt` (used by the
   copy-detection check in `jlpt-question-writer/validate.py`).
6. Run `uv run python -m evals.retrieval` and report hit-rate before/after.

## Cost
Use the Batch API for page extraction when there are more than ~20 pages. Log total cost.
