# JLPT Sensei AI — Product & Build Plan

_Last updated: 2026-12-15. This file replaces the planning chats so nothing is lost when moving accounts._

## 1. What it is
A free, open-source, responsive web app that helps students and working professionals practise
for the JLPT, N5 → N2. Built AI-native on Claude, and published as public portfolio work for AI
engineering roles.

**v1 scope:** vocabulary, kanji, grammar, reading. **Not in v1:** listening, speech, travel
role-play, native mobile app, payments.

## 2. Users
- Students preparing for JLPT N5–N2
- Foreign professionals working with Japanese teams (later: a "Business Japanese" track)

## 3. v1 features (2-week MVP)
| Feature | Notes |
|---|---|
| Practice mode | Pick level + section, answer, instant feedback with stored explanation |
| Mock test | Timed N5 test, real section structure, score + review at end |
| AI tutor chat | RAG over curriculum notes, answers with citations, Haiku, capped |
| Mistake history | "Practise my mistakes" drill |
| Progress page | Accuracy by level/section/grammar point |
| Login | Supabase Auth (GitHub / Google) — needed only for tutor + saved progress |
| BYOK | Users can paste their own Anthropic key for unlimited tutor use (browser-only) |

**v1.1+:** N3/N2 content at scale, spaced repetition (SRS), memory tool for learner profile,
advisor tool for the tutor, JLPT MCP server, Business Japanese track, listening (v2).

## 4. Architecture
```
Next.js (Vercel) ──reads public questions──▶ Supabase (Postgres + pgvector + Auth, RLS on)
      │                                              ▲
      └──tutor chat / progress──▶ FastAPI (Render) ──┘
                                     │
                                     ├─ Anthropic API (Haiku live; Sonnet/Opus offline)
                                     └─ Voyage AI (embeddings + rerank)

GitHub Actions: CI · evals · content factory (Agent SDK + Batch API) · keep-alive
```

### Content factory (offline, GitHub Action → PR)
Planner (pick curriculum gaps) → Writer (Sonnet, jlpt-question-writer skill, structured output)
→ Critic (separate model call / Opus for hard items: solve blind, check level, ambiguity,
originality) → Validator (validate.py via code execution) → explanation stored with item → PR.

### RAG
- Text: grammar notes / vocab chunks → Voyage text embeddings (512 dims) + Postgres full-text
  (Japanese tokenised with SudachiPy) → hybrid search → Voyage rerank → Claude with citations.
- Multimodal: scanned pages (no text layer) → Claude vision/PDF extraction to structured JSON;
  page images also embedded with a Voyage multimodal model so visual pages stay searchable.
- Private sources (textbooks you own) are retrieval-only: used to ground generation and check
  level; never shown to users, never committed.

## 5. Claude features used (and where)
**In the product:** Messages API + structured outputs · Haiku/Sonnet/Opus tiering · Batch API ·
prompt caching · PDF + vision · citations · adaptive thinking / effort · Agent SDK (factory) ·
Agent Skills (question-writer skill shared by Claude Code and the factory) · code execution tool
(validation) · later: memory tool, advisor tool, own MCP server.

**In development:** Claude app Projects + Docs (planning, ADRs) · Claude Code with CLAUDE.md,
plan mode, project skills, bundled /run /verify /code-review /debug, custom subagents, hooks,
MCP servers (Supabase, GitHub) · dynamic workflows for pre-launch audits · Claude Code GitHub
Actions (@claude + PR review with REVIEW.md) · Claude in Chrome for UI checks · packaging the
.claude/ setup as a public plugin.

## 6. Cost model (target: ~$0/month hosting)
| Item | Plan | Cost |
|---|---|---|
| Frontend | Vercel Hobby (non-commercial use only) | $0 |
| API | Render free web service (sleeps when idle; only tutor waits) | $0 |
| DB/Auth/vectors | Supabase free (500 MB DB/project; keep-alive job vs inactivity pause) | $0 |
| Jobs | GitHub Actions (public repo) | $0 |
| Embeddings | Voyage free token allowance | ~$0 |
| Content generation | Batch API + caching, fixed one-time budget | e.g. $20 one-time |
| Tutor chat | Haiku, per-user daily cap, monthly kill-switch, BYOK | e.g. $5–10/month cap |
| Domain | optional | ~$10/year |

Free-tier limits change — re-check each provider's pricing page before launch.

**Cost rules:** practice/mock tests never call an LLM live; explanations pre-generated; only the
tutor is live; every LLM call logs cost (Langfuse); Anthropic Console spend limit set.

## 7. Content & licensing
- Code: MIT or Apache-2.0.
- Public data: open datasets (JMdict, KANJIDIC, Tatoeba — check each licence, keep attribution in
  `data/open/LICENSES.md`) + original generated questions.
- Textbooks (Minna no Nihongo, 日本語初歩): private reference only, in `data/private/`, never
  committed or displayed. No textbook sentences, scenarios or character names in content.
- No employer data (Slack, scrum notes, internal docs) in the repo or public data.
- Not legal advice — check licences before a public launch.

## 8. 2-week MVP schedule
| Day | Goal | Done when |
|---|---|---|
| 1 | Repo, CLAUDE.md, FastAPI + Next.js scaffold, Supabase + pgvector, deploy hello-world, CI | Both URLs live, CI green |
| 2 | DB schema (users, questions, attempts, sources, chunks) + question API | Questions saved/fetched via API |
| 3 | Seed N5 items (original, from your own notes) as structured JSON | ~150 N5 items in DB |
| 4 | Practice UI, mobile-first | Practise N5 on phone |
| 5 | Stored explanations shown on wrong answers | Explanation visible instantly |
| 6 | Ingestion: PDF/scan → Claude vision → notes → Voyage embeddings | Notes searchable |
| 7 | RAG tutor: hybrid search + rerank + citations + streaming | Tutor answers with sources |
| 8 | Content factory: writer + critic agents, skill, code-exec validation | One run gives checked N4 items |
| 9 | Factory as manual GitHub Action with budget cap → PR | ~300 N4 items, cost/item recorded |
| 10 | Mock test: timer, sections, score, review | Full N5 mock works |
| 11 | Auth, progress page, mistake history, mistake drill | Progress saved per user |
| 12 | Eval suite (golden set, LLM-as-judge) in CI, PR comments | Eval score on PRs |
| 13 | Rate limits, budget kill-switch, BYOK, Langfuse, spend limit (stretch: MCP server) | No broken flows; guards tested |
| 14 | README (diagram, eval + cost tables), demo GIF/video, launch post | Public launch |

If behind: shrink Day 9 to ~100 items and drop the stretch goal.

## 9. Portfolio packaging
README with architecture diagram, eval table (answer-key accuracy, level accuracy, retrieval
hit-rate), cost per 1,000 questions (with/without batch + caching), latency. Three write-ups:
(1) multimodal RAG over scanned Japanese textbooks, (2) multi-agent question factory with critic
and evals, (3) model tiering + caching for a free AI app. Demo video, live URL, public plugin.
