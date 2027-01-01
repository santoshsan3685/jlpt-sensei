# Handoff

Current state, for a new session, account or tool. Update it at the end of every working session.

_Last updated: 2027-01-01_

## Where we are
`main` and `development` both have everything built so far: scaffold, schema, ingestion, practice and
the plan (PR 13, 2026-12-30).

Deployment (Step 4):
- **Supabase: live**, Tokyo region, migration 0002. All content is loaded except the embeddings, and
  the public role can't read attempts.
- **Render (API): live** at https://jlpt-sensei-api.onrender.com, in Singapore. It deploys from
  `development` while we test; switch it to `main` before sharing the app. It uses the live database.
  Measured 2027-01-01 from a Mac: about 0.08 s without the database, 0.3-0.5 s with it.
- **Vercel (frontend): live** at https://jlpt-sensei-six.vercel.app, and the API accepts requests from it.
  Practice on a phone works and the score is saved (owner, 2027-01-01).

Work flow: a small branch from `development`, a PR with CI and a Claude review, then a merge commit.
`development` goes to `main` by PR too. The owner does all git work.

Checked locally: 93 backend tests pass, frontend lint and build pass, and a full practice round works
in Chrome at phone width. Real Voyage embeddings have never been run.

## Current goal: public beta by the end of 3 January 2027
Scope: N5 units 1-25, and N4 units 26-30 as a preview. No login, mock tests, tutor or live LLM calls.
New questions keep the current explanation format; 4.9-4.11 come after the launch. The full checklist,
the counts per unit and the cut order are in `docs/STEP_BY_STEP.md`.

- [x] 1. Finish 4.6 (round on a phone) and 4.7 (rate limit)
- [ ] 2. Blockers: About page with credits, content licence, workplace rows, Beta badge, report link
- [ ] 3. Content: units 9-25, then 26-30; write, validate, blind solve, drop mismatches
- [ ] 4. Audit, CI green, merge to `main`, switch Render and Vercel to `main`

Decided 2027-01-01: original content is CC BY-SA 4.0; workplace rows stay, not shown in the app; reports
go to GitHub issues, with a Google Form after the launch; units 31-50 stay "Grammar notes only".

**Next:** load units 14-17 into Supabase, then units 18-25 and the other launch blockers.

## Known problems
- Only units 1-17 have questions (157 of about 1,200 planned). Data gaps are listed in Step 3.
- Four question formats in `PLAN.md` §2 are rejected by `validate.py`: usage, text grammar, medium
  reading and information retrieval. Ingestion accepts any format name (substeps 4.9-4.10).
- The tanos.co.uk licence is unconfirmed and original content has no licence yet
  (`data/open/LICENSES.md`).
- Browser tests are not in the repo, so CI doesn't run them.
- The first requests to a sleeping Render instance can return 502 instead of waiting.
- `evals.yml` and `content-factory.yml` call `backend/evals` and `backend/factory`, which don't exist
  yet, so those workflows fail if they run.
- `CLAUDE.md` mentions `/verify`, but the repo has no such skill.

## Decisions already made
- Questions removed from the files are retired, not deleted, so past answers stay valid. Ingestion
  refuses to run when it finds no question files.
- Unit examples were rewritten as original sentences; book check done by the owner (2026-12-30).
- The `workplace-general` rows are general vocabulary, not company material (owner, 2026-12-30).
- Practice never calls an LLM. The answer is sent with the question, so feedback is instant.
- Options are shuffled when shown, because the first stored option is right too often.
- Learners are an anonymous browser ID until login exists.
- Mock questions never become search chunks.
- Settings come only from real environment variables; no dotenv file is loaded implicitly.
- The answer limit uses `CF-Connecting-IP`. Checked live on 2027-01-01: faked headers don't get around
  it, and a phone could save answers while another address was at its limit.
- N5 questions use only N5 kanji, except the questions in `KANJI_RULE_EXEMPT` in `validate.py`.
  The owner accepts a few exceptions when the word itself is N5, such as 上手.
- No vector index yet: at about 900 chunks an exact scan is fine.

### Question schema (owner, 2027-01-01; build after the beta launch)
- `explanation` becomes an object:
  - `summary`: why the answer is right. The 64 existing explanations move here unchanged.
  - `translation`: the question in English.
  - `passage_translation`: optional, for any question with a passage (the reading formats and
    `text_grammar`).
  - `word_glosses`: a list of `surface`, `reading` and `meaning`.
  - `option_notes`: all four, in stored option order, because options are shuffled on screen. Learners
    should see what every option means; the correct one can be short.
  - `tip`: optional.
- English text is stored as locale maps (`{"en": "..."}`). English is required and is the fallback.
  This covers questions only; unit titles and word meanings are not converted yet.
- Review status is kept per language. The 64 existing questions start as `draft`, and drafts stay
  visible until substep 3.9 is done. A draft may have missing parts; an approved question may not.
- No `access` field: the questions are public, so it would protect nothing. No `version` field: a
  question whose meaning changes gets a new id and the old one is retired.
- Two PRs: first the rules, database change and conversion; then the screen layout. The new
  explanation is added next to the old one, which is removed once the app has switched.
- Substep 3.3 (basic words such as 学生) comes before the word glosses are written.

## Start on a new account or tool
1. Clone the repo, check out `development`, and follow "Run locally" in `README.md`.
2. Run `cd backend && uv run pytest -q`. Expect 85 passed before changing anything.
3. First message: *"Read AGENTS.md and docs/HANDOFF.md, then start the next substep."*

Not in the repo, so set these up again: API keys, GitHub login, MCP tokens, personal `~/.claude` rules
and skills, and chat history.
