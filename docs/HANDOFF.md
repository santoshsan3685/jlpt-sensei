# Handoff

Current state, for a new session, account or tool. Update it at the end of every working session.

_Last updated: 2026-12-30_

## Where we are
Branches are stacked. Nothing is merged, no PR is open and nothing is deployed. CI has not run on them.

| Order | Branch | Contains |
|---|---|---|
| 1 | `chore/ai-native-stack` | Plan, curriculum, 50 units, 64 questions |
| 2 | `feat/scaffold` | FastAPI, Next.js, `/health`, Dockerfile, `render.yaml` |
| 3 | `feat/schema` | Tables, pgvector, row-level security |
| 4 | `feat/ingestion` | `python -m ingest.run` |
| 5 | `feat/practice-ui` | `/learn`, `/learn/[unit]`, `/practice` |
| 6 | `docs/step-by-step-plan` | These documents |

Checked locally: 78 backend tests pass, frontend lint and build pass, and a full practice round works
in Chrome at phone width. Real Voyage embeddings have never been run.

**Next:** substep 1.1 in `docs/STEP_BY_STEP.md`.

## Known problems
- Only units 1-8 have questions (64 of about 1,200 planned). Data gaps are listed in Step 3.
- Unit examples that resembled textbook sentences were rewritten on 2026-12-30. They still need a
  check against the book by the owner; the old versions remain in git history.
- Two dataset licences in `data/open/LICENSES.md` still say "Check licence".
- Removing a question from the files doesn't remove it from the database; ingestion only warns.
- The per-client rate limit may be bypassed with a faked address. Check on Render (substep 4.7).
- `evals.yml` and `content-factory.yml` call `backend/evals` and `backend/factory`, which don't exist
  yet, so those workflows fail if they run.
- `CLAUDE.md` mentions `/verify`, but the repo has no such skill.

## Decisions already made
- The `workplace-general` rows are general vocabulary, not company material (owner, 2026-12-30).
- Practice never calls an LLM. The answer is sent with the question, so feedback is instant.
- Options are shuffled when shown, because the first stored option is right too often.
- Learners are an anonymous browser ID until login exists.
- Mock questions never become search chunks.
- Settings come only from real environment variables; no dotenv file is loaded implicitly.
- No vector index yet: at about 900 chunks an exact scan is fine.

## Start on a new account or tool
1. Clone the repo, check out the last branch in the table, and follow "Run locally" in `README.md`.
2. Run `cd backend && uv run pytest -q`. Expect 78 passed before changing anything.
3. First message: *"Read AGENTS.md and docs/HANDOFF.md, then start the next substep."*

Not in the repo, so set these up again: API keys, GitHub login, MCP tokens, personal `~/.claude` rules
and skills, and chat history.
