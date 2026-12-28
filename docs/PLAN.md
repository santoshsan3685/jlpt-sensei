# JLPT Sensei AI — Plan (v1: JLPT N5 + N4, RAG-based)

_Last updated: 2026-12-24. No fixed launch date; the dates in §8 are historical._

_Working order, substeps and tests: [STEP_BY_STEP.md](STEP_BY_STEP.md)._

## 1. What v1 is
A free, open-source, mobile-first web app that **teaches JLPT N5 and N4 by asking questions**, with a
**RAG-grounded AI tutor** that answers grammar/vocab questions from the app's own knowledge base and
cites its sources.

**In v1:** N5 + N4 · 文字・語彙, 文法, 読解 (no listening/audio/voice) · 50 units (standard beginner
order: units 1–25 ≈ N5, 26–50 ≈ N4) · practice mode · stored explanations · "Explain more" (RAG) ·
AI tutor chat (RAG + citations) · N5 & N4 mock tests · mistakes drill + simple SRS · progress page.

**Not in v1 (January, v1.1+):** audio/voice/"Speak Fast" track, N3+, multimodal ingestion of private
textbook scans, Agent SDK content factory with personal API key, payments.

## 2. Content
| Source | Used for | Public? |
|---|---|---|
| `data/open/curriculum/public_subset.json` (master dataset) | Curriculum items: vocab, grammar, phrases with levels | Yes |
| `data/open/units/units.json` (50-unit map) | Unit structure, grammar per unit, unit notes | Yes |
| `data/open/questions/*.questions.json` | ~1,200 original questions (≈600 N5, ≈600 N4) incl. explanations | Yes |
| Tatoeba (N5/N4-filtered) | Extra example sentences for RAG | Yes (CC BY, attribute) |
| Minna no Nihongo I/II | Scope/order check by the author only | **No** — never committed, never shown |

Question types per level mirror the real exam sections: kanji reading · orthography · context
vocab · paraphrase · usage (N4) · grammar form · sentence order (★) · text grammar · short/medium
reading · information retrieval. Every question links to a curriculum `item_id` and a `unit`.
Mock-test questions are a reserved set never shown in practice.

## 3. Architecture
```
INGESTION (CLI / GitHub Action)
 master + units + explanations + Tatoeba → chunk (1 grammar point | 1 word | 1 example | 1 unit note | 1 explanation)
 → SudachiPy tokens (tsvector) → Voyage text embeddings (512-d) → Postgres/pgvector (Supabase)

QUERY (FastAPI /tutor, /explain)
 ① parse query (level, unit, language) ② hybrid retrieval: pgvector + Japanese full-text, metadata filters
 (level ≤ user level, visibility=public) ③ RRF merge → Voyage rerank → top 5
 ④ Claude Haiku + citations + prompt caching → streamed answer ⑤ log query, sources, cost (Langfuse)
```
No RAG framework — plain Python (retrieve → fuse → rerank → generate), easy to explain and test.

## 4. Stack
Next.js (App Router) + TypeScript + Tailwind + shadcn/ui · Python 3.12 + FastAPI + Pydantic v2 +
SQLAlchemy 2 + Alembic (uv) · Supabase Postgres + pgvector + Auth · SudachiPy · Voyage AI (multilingual
embeddings + rerank) · Claude API (Haiku tutor, Sonnet generation, Opus checker; citations, structured
outputs, prompt caching, Batch API) · Langfuse · GitHub Actions · Vercel + Render + Supabase (free tiers).

## 5. Data model
`units` · `curriculum_items` (id V/G/P…, type vocab|grammar|phrase, level, level_estimated, category…)
· `questions` (item_id, unit, level, section, format, stem, options, answer_index, explanation,
is_mock) · `sources` · `chunks` (text, embedding vector(512), tokens tsvector, level, unit, item_id,
type, source, visibility) · `attempts` · `user_item_stats` (correct, wrong, ease, due_at) · `tutor_logs`.

## 6. Quality & evals (in CI)
- Content: `validate.py` + independent checker pass (solve blind) → answer-key agreement rate.
- Retrieval: 50 golden queries with expected `item_id`s → hit@5, MRR.
- Generation: faithfulness (LLM judge: is every claim supported by cited chunks?), citation validity.
- Scores posted on every PR; numbers go in the README.

## 7. Cost (target $0 hosting)
Practice + mock tests never call an LLM. Live AI = tutor + "Explain more" only: Haiku, prompt
caching, 10 tutor questions/user/day, per-IP limit, monthly budget kill-switch, BYOK. Embeddings
within Voyage free allowance. Anthropic Console spend limit set.

## 8. Schedule (Dec 25 → 31)
| Day | Content | App |
|---|---|---|
| Dec 25 | 50-unit map, N5/N4 vocab + grammar notes | Scaffold, deploy, CI; schema incl. chunks + pgvector |
| Dec 26 | N5 questions units 1–13 | Ingestion pipeline + seed |
| Dec 27 | N5 units 14–25 + reading | Practice UI + explanations |
| Dec 28 | N4 units 26–38 | Hybrid retrieval + rerank + retrieval evals |
| Dec 29 | N4 units 39–50 + reading; mock sets | Tutor + "Explain more" + cost guards |
| Dec 30 | Checker pass, fixes | Mock tests, auth, progress, mistakes/SRS; faithfulness evals |
| Dec 31 | Data freeze | Polish, README, launch |
If behind: 5 reading questions per level; N4 mock test ships Jan 2.

## 9. Licensing
Code Apache-2.0. Data: original content + open datasets with attribution (`data/open/LICENSES.md`:
JLPT word lists, JMdict/EDRDG, kanji-data, Tatoeba). No textbook text, no employer data.

## 10. AI stack
**Models**
| Role | Model | Used for |
|---|---|---|
| Tutor | Haiku 5.5 (`claude-haiku-5-5`) | Live chat and "Explain more" |
| Generation | Sonnet 5.6 (`claude-sonnet-5-6`) | Questions and explanations (offline) |
| Checker | Opus 5.6 (`claude-opus-5-6`) | Blind-solving questions, answer-key check (offline) |

**Claude API features (v1)**
- **Search-result blocks + citations** (tutor): each retrieved chunk is sent as a `search_result`
  block, so answers cite the chunk's source and title.
- **Structured outputs** (generation, checker): JSON schema, then Pydantic validation. Not used in
  the same request as citations; the API rejects that combination.
- **Prompt caching:** stable system prompt first, retrieved chunks and the question after it.
- **Adaptive thinking + effort:** effort set explicitly per route: low for the tutor, higher for the
  checker, tuned against the evals.
- **Batch API:** all bulk generation and checking.
- **Advisor tool (stretch, beta):** Sonnet 5.6 generates and consults Opus 5.6 on hard items.

**Retrieval**
- **Embeddings:** `voyage-context-4` contextualized chunk embeddings for the knowledge base, Voyage 4
  (`voyage-4`) for standalone text; 512 dims. A query must use the same model as the index it searches.
- **Hybrid retrieval:** pgvector + Japanese full-text search, merged with Reciprocal Rank Fusion (RRF).
- **Rerank:** Voyage `rerank-3`, top 5 to the tutor.

**Evals and observability**
- Retrieval: hit@5, MRR. Generation: faithfulness, citation validity. Content: answer-key agreement.
- The `rag-eval` skill compares each run with `backend/evals/history.json` and flags drops over 3 points.
- Langfuse: tokens, cost, latency and retrieved sources for every live call.

**v1.1:** memory tool (remembers a learner's weak points) · Claude Agent SDK content factory · our own
MCP server over the curriculum and question bank.
