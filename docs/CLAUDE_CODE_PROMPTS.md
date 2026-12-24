# Daily prompts for Claude Code (v1: N5 + N4, RAG)

Start each in plan mode (Shift+Tab), approve the plan, then let it build. One prompt per session
(`/clear` between days). Each assumes CLAUDE.md and docs/PLAN.md are in the repo.

---

**Dec 25 — Scaffold, deploy, schema**
> Read CLAUDE.md and docs/PLAN.md. Scaffold `backend/` (FastAPI, uv, ruff, pytest, `/health` + test)
> and `frontend/` (Next.js App Router, TypeScript, Tailwind, shadcn/ui; home page calls `/health`).
> Add Alembic and the schema from PLAN.md §5: units, curriculum_items, questions, sources, chunks
> (pgvector `vector(512)` + `tsvector` + metadata incl. visibility), attempts, user_item_stats,
> tutor_logs. Enable RLS: public read on units/curriculum_items/non-mock questions/public chunks;
> owner-only on attempts, user_item_stats, tutor_logs. Add Dockerfile + render.yaml. Run tests, then
> give me exact deploy steps for Render, Vercel and Supabase.

**Dec 26 — Ingestion pipeline**
> Use the ingest-source skill. Build `backend/ingest/` with a CLI `uv run python -m ingest.run`:
> load `data/open/curriculum/public_subset.json`, `data/open/units/units.json` and
> `data/open/questions/*.questions.json`; upsert units, curriculum_items and questions by id; build
> chunks (one per grammar point, word, unit note, question explanation) with level/unit/item_id/type/
> source/visibility; tokenise Japanese with SudachiPy into a tsvector; embed with Voyage (512 dims,
> batch, skip unchanged text by content hash). Mock APIs in tests. Report counts at the end.

**Dec 27 — Practice UI**
> Build `/learn` (level → unit list with progress), `/learn/[unit]` (unit grammar note + "Start
> practice"), and `/practice` (one question card at a time, 4 large options, instant feedback, stored
> explanation + extra example with furigana, next button, progress bar). Support the sentence-order
> (★) format. Record attempts via `POST /attempts` and update user_item_stats. No live LLM calls.
> Mobile first; use /verify on a narrow viewport.

**Dec 28 — Hybrid retrieval + evals**
> Build `backend/app/services/rag/`: `retrieve(query, level, unit=None, k=20)` running pgvector cosine
> search and Postgres full-text search (SudachiPy tokens) with metadata filters (visibility=public,
> level ≤ user level); merge with Reciprocal Rank Fusion; rerank with Voyage to top 5. Write
> `backend/evals/retrieval.py` with 50 golden queries (English and Japanese) → expected item_ids, and
> report hit@5 and MRR. Make `.github/workflows/evals.yml` run it and comment on PRs.

**Dec 29 — Tutor + "Explain more"**
> Build `POST /tutor/chat` (streaming) and `POST /questions/{id}/explain`: retrieve → Claude Haiku with
> the Citations feature over the top chunks, prompt caching on the system prompt, answer at the user's
> level, refuse to answer beyond the sources ("not in my notes — see unit X"). Require login; add
> per-user daily limit (10), per-IP limit, monthly budget kill-switch, BYOK (key only in browser),
> and Langfuse cost logging. Build the chat UI with clickable source chips. Run the security-reviewer
> subagent and fix findings.

**Dec 30 — Mock tests, auth, progress, faithfulness evals**
> Build `/mock/N5` and `/mock/N4` from is_mock questions: sections in exam order, timer per section,
> no feedback during the test, score + section breakdown + full review. Add Supabase Auth (GitHub +
> Google), `/progress` (accuracy by level/section/unit; use the dataviz skill) and "Practise my
> mistakes" with simple SRS (due_at from user_item_stats). Add `backend/evals/faithfulness.py`
> (LLM-judge on 20 tutor answers + citation validity) to the eval workflow.

**Dec 31 — Polish + launch**
> Error/empty/loading states, 404, basic SEO, PWA manifest. Write the README with the
> engineering:documentation approach: what it is, live URL, demo GIF, architecture diagram, eval table
> (answer-key agreement, hit@5, MRR, faithfulness), cost table, self-host with BYOK, licences. Run a
> final audit for secrets, private data and licences, then tag v1.0.0.
