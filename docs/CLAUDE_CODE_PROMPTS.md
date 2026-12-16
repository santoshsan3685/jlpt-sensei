# Daily prompts for Claude Code

Paste one per day into Claude Code (start each in plan mode, approve the plan, then let it build).
Each prompt assumes CLAUDE.md and docs/PLAN.md are in the repo.

---

**Day 1 — Scaffold & deploy**
> Read CLAUDE.md and docs/PLAN.md. Scaffold `backend/` (FastAPI, uv, ruff, pytest, `/health`
> route + test) and `frontend/` (Next.js App Router, TypeScript, Tailwind, shadcn/ui, a home page
> that calls `/health`). Add a Dockerfile for the backend and `render.yaml`. Don't add DB or AI
> code yet. Run lint + tests, then give me the exact steps to deploy to Render and Vercel.

**Day 2 — Schema & question API**
> Plan the Postgres schema for: users (Supabase auth id), questions (matching
> .claude/skills/jlpt-question-writer/schema.json), attempts, sources, chunks (pgvector 512).
> Create Alembic migrations, enable RLS with a read-only public policy on approved questions.
> Use the add-api-endpoint skill for `GET /questions` (filter by level, section, limit) and
> `POST /attempts`. Then use the test-writer subagent.

**Day 3 — Seed N5**
> Using the jlpt-question-writer skill, write 150 original N5 items (vocabulary 50, kanji 40,
> grammar 40, reading 20) with explanations. Validate with validate.py, then run the
> jlpt-content-checker subagent and drop or fix flagged items. Save to
> `data/open/seed/N5.questions.json` and add a `seed` command that loads it.

**Day 4 — Practice UI**
> Build `/practice` in the frontend: choose level + section, show one question card at a time,
> 4 large tap-friendly options, immediate correct/incorrect state, next button, progress bar.
> Mobile first. Read questions directly from Supabase with the anon key (read-only RLS).
> Use /verify to check it on a narrow viewport.

**Day 5 — Explanations**
> On a wrong answer, show the stored explanation and extra example (with furigana for kanji).
> Record the attempt via `POST /attempts`. No live LLM calls in this flow.

**Day 6 — Ingestion (multimodal)**
> Use the ingest-source skill. Build `backend/ingest/` for: open datasets, text PDFs, and scanned
> PDFs (Claude vision → structured JSON validated by Pydantic). Embed text chunks with Voyage
> (512 dims) and page images with a Voyage multimodal model. Mark private sources
> `visibility='private'`. Add a CLI and tests with mocked APIs.

**Day 7 — RAG tutor**
> Build `POST /tutor/chat` (streaming): hybrid retrieval (pgvector + Postgres full-text with
> SudachiPy tokens) → Voyage rerank → Claude Haiku with citations and prompt caching on the
> system prompt + grammar reference. Require login. Build the chat UI showing cited sources.

**Day 8 — Content factory**
> Build `backend/factory/` with the Claude Agent SDK: planner → writer (Sonnet, loads the
> jlpt-question-writer skill) → critic (solves blind, checks level/ambiguity/originality) →
> validator (runs validate.py via code execution). Output validated JSON + cost report.
> Respect `--budget-usd` as a hard stop.

**Day 9 — Batch + Action**
> Switch the writer and critic steps to the Batch API. Wire `.github/workflows/content-factory.yml`
> so a manual run opens a PR with new items. Do one run for N4 (target ~300 items within budget)
> and write the cost per 1,000 items into docs/COSTS.md.

**Day 10 — Mock test**
> Build `/mock/N5`: sections in JLPT order, a timer per section, no feedback during the test,
> score + section breakdown + full review at the end. Assemble tests from the bank with a
> balanced mix of formats.

**Day 11 — Progress & mistakes**
> Add Supabase Auth (GitHub + Google). Build `/progress` (accuracy by level, section, grammar
> point — use the dataviz skill for charts) and "Practise my mistakes".

**Day 12 — Evals in CI**
> Build `backend/evals/`: a golden set of 50 hand-checked items, answer-key agreement (model solves
> blind), level-fit judge, retrieval hit-rate. `--max-cost-usd` cap. Output markdown.
> Make `.github/workflows/evals.yml` pass and comment on PRs.

**Day 13 — Guards & polish**
> Add per-user daily limits and per-IP limits on the tutor, a monthly budget kill-switch with a
> friendly "tutor resting" state, BYOK (key stays in browser, sent per request, never logged),
> Langfuse cost tracing. Then run the security-reviewer subagent and fix everything it flags.
> Stretch: a small MCP server exposing `get_question`, `explain_grammar`.

**Day 14 — Launch**
> Use the engineering:documentation approach to write the README: what it is, live URL, demo GIF,
> architecture diagram, eval table, cost table, how to self-host with BYOK, licences. Run a
> final pre-launch audit (secrets, private data, licences). Draft a short launch post.
