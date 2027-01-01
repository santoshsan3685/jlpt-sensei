# Step-by-step plan

How we work from here: one small substep at a time, each one understood and tested before the next.
`docs/PLAN.md` says **what** we are building. This file says **in what order**, and how we know each
part works.

## The loop for every substep
1. **Explain:** Claude says what we are about to do, why, and what the alternatives are.
2. **Test first:** we agree what "working" means and write that check.
3. **Build:** the smallest change that passes the check.
4. **Run:** the new test, then the full suite. You see the real output.
5. **You try it:** you run one command or click one page, and ask questions.
6. **Stop:** you say "next". Then we commit and tick the box.

A substep is done only when its "Works when" is true. If a test fails, we fix it before moving on.
To write the code yourself, say "hint first" and Claude will guide you instead.

**Status:** `[ ]` to do · `[x]` done · Steps 1-2 are built already, so there the box means *you
understand it*.

---

## Beta launch checklist (target: end of 3 January 2027)
**In:** N5 units 1-25, and N4 units 26-30 as a preview.
**Out:** login, mock tests, tutor, any live LLM call. New questions use the current explanation format;
4.9-4.11 move to after the launch.

**1. Finish the deployment**
- [x] 4.5 Render
- [x] 4.6 Vercel and CORS: a full round on a phone, and the score appears
- [x] 4.7 Rate limit: a faked address doesn't get around it

**2. Launch blockers**
- [ ] About page with the EDRDG acknowledgement and the other data credits
- [ ] Licence for the original content: CC BY-SA 4.0 (decided), written in `LICENSES.md` and on the About page
- [x] 3.1 Workplace rows: kept, and not shown in the app (decided)
- [ ] Beta badge, and wording that says N4 is a preview
- [ ] "Report a problem" link: a GitHub issue that includes the question id

**3. Content**, one unit at a time: units 9-25, then 26-30
- [ ] Write 10 drafts with `jlpt-question-writer`, covering every grammar point; aim to keep about 8
- [ ] `validate.py` passes
- [ ] `jlpt-content-checker` solves a copy with the answers and explanations removed
- [ ] Drop every mismatch or doubtful question. Don't fix it now
- [ ] The owner skims the kept questions for naturalness and level
- [ ] Record the counts below, load the batch, and play a sample
- [x] The same blind solve for the 64 questions in units 1-8, which never had one

| Unit | Written | Dropped | Kept | Grammar points without a question |
|---|---|---|---|---|
| 1-8 | 64 old, 10 new | 3 | 71 | none |
| 9 | 10 | 1 | 9 | none |
| 10 | 10 | 0 | 10 | none |
| 11 | 10 | 1 | 9 | none |
| 12 | 10 | 0 | 10 | none |
| 13 | 10 | 0 | 10 | none |
| 14 | 10 | 1 | 9 | none |
| 15 | 10 | 0 | 10 | none |
| 16 | 10 | 1 | 9 | none |
| 17 | 11 | 1 | 10 | none |
| 18 | 11 | 0 | 11 | none |
| 19 | 11 | 0 | 11 | none |
| 20 | 11 | 1 | 10 | none |
| 21 | 12 | 2 | 10 | none |

**4. Final audit and release**
- [ ] Secret scan clean; no private textbook data in the files or the git history
- [ ] CI green on `development`, then merge to `main`
- [ ] Render and Vercel switched to `main`
- [ ] Keep-alive secrets set, so the free database isn't paused
- [ ] One full round on a phone on the public site

**After the launch:** add a Google Form for reports, because most learners have no GitHub account.

**If we fall behind, cut in this order:** units 26-30; then from 8 to 5 questions per unit, still covering
every grammar point; then the last N5 units, which stay "Grammar notes only".
**Never cut:** the credits and licence, the rate limit, the blind solve, the final audit.

---

## Step 1: Understand the foundation (built)
Start the database once with `docker compose up -d db`. Run the commands below from `backend/`.

| | Substep | Idea to learn | Try it | Works when |
|---|---|---|---|---|
| [ ] | 1.1 API and `/health` | How a request reaches a FastAPI route | `uv run pytest -q tests/test_health.py` | 3 tests pass |
| [ ] | 1.2 Tables | Why units, items, questions and attempts are separate | `docker compose exec db psql -U postgres -d jlpt -c "\dt"` | You see 9 tables |
| [ ] | 1.3 Migrations | Changing a database safely, step by step | `uv run alembic check` | "No new upgrade operations detected" |
| [ ] | 1.4 Access rules | Who may read which row (row-level security) | `docker compose exec db psql -U postgres -d jlpt -c "SET ROLE anon; SELECT * FROM attempts"` | "permission denied" |
| [ ] | 1.5 Prove the rules | A test is only useful if it can fail | `uv run pytest -q tests/test_schema.py` | 12 pass; remove one `REVOKE` and they fail; put it back |

## Step 2: Understand the data flow (built)

| | Substep | Idea to learn | Try it | Works when |
|---|---|---|---|---|
| [ ] | 2.1 Validate files | Stop bad data before it reaches the database | Change an `item_id` to `G404`, run 2.4's command, undo it | It names the problem and writes nothing |
| [ ] | 2.2 Japanese tokens | Splitting text that has no spaces; dictionary forms | `uv run python -c "from app.services.japanese import tokenize; print(tokenize('本を読みました'))"` | You see 読む, not 読みました |
| [ ] | 2.3 Chunks | What a tutor searches: one idea per chunk | `docker compose exec db psql -U postgres -d jlpt -c "SELECT type, count(*) FROM chunks GROUP BY 1"` | 4 types, 899 in total |
| [ ] | 2.4 Safe re-runs | Upsert: running twice changes nothing | `uv run python -m ingest.run --skip-embeddings`, twice | Same counts both times |
| [ ] | 2.5 Practice API | The server grades; a retry counts once | `uv run pytest -q tests/test_practice.py tests/test_input_edges.py` | All pass |
| [ ] | 2.6 Practice page | From click to saved answer | Start both apps (see README), answer a round | The unit list shows your score |

## Step 3: Refine the data
Measured on 2026-12-28. Every substep adds an automatic check, so the problem can't come back.

| | Substep | Now | Works when |
|---|---|---|---|
| [ ] | 3.1 Confirm where the data came from (**you**) | The `workplace-general` tag is gone, its rows are still there; 597 rows are in workplace categories (IT, scrum, leave and so on). Two open licence entries: tanos.co.uk and our original content | You confirm or remove rows; `LICENSES.md` has no open entries |
| [ ] | 3.2 Data quality report | Numbers are found by hand | One command prints every number in this table |
| [ ] | 3.3 Add missing basic N5 words | 246 N5 words; 学生, 先生, 学校 and 駅 are missing | Every word tested in a question exists |
| [ ] | 3.4 Link questions to items | 29 of 64 have no `item_id` | 0 without a link |
| [ ] | 3.5 Clean search tokens | Our own "Example" label is indexed as a word | The label is gone from the tokens |
| [ ] | 3.6 Add readings | 0 of 64 questions have `reading_kana` | Every question with kanji has a reading, spot-checked by you |
| [ ] | 3.7 Add example sentences | 0 of 542 N5/N4 words and 0 of 64 questions have one | Words used in units 1-8 and all 64 questions have an original example |
| [ ] | 3.8 Fill gaps in units 1-8 | No question for 〜は〜です, これ／それ／あれ, ここ／そこ／あそこ, 〜時〜分, どんな | Every grammar point has at least one question |
| [ ] | 3.9 Independent check | Four bad questions were found by reading | A checker solves all questions without the key; every mismatch is reviewed |

## Step 4: Go live with what works

| | Substep | Idea to learn | Works when |
|---|---|---|---|
| [ ] | 4.1 Log in to GitHub (**you**) | – | `gh auth status` says "Logged in" |
| [x] | 4.2 First PR and CI | What CI checks, and why PRs are stacked | All CI jobs are green |
| [x] | 4.3 Merge the rest in order | Reading a diff; `/code-review` | `main` has all of it, CI green |
| [x] | 4.4 Supabase | Connection pooler; running migrations remotely | Unit count is 50 in Supabase; anon can't read attempts |
| [x] | 4.5 Render | Containers, health checks, cold starts | The public `/health` URL answers |
| [x] | 4.6 Vercel and CORS | Why a browser blocks other sites | You finish a round on your phone |
| [x] | 4.7 Check the rate limit | How proxies pass on the caller's address | A faked address doesn't get around the limit |

After the beta launch (moved on 2027-01-01):

| | Substep | Idea to learn | Works when |
|---|---|---|---|
| [x] | 4.8 Decide the question schema (**you**) | Changing stored data once, not several times | The decision is written in `HANDOFF.md` |
| [ ] | 4.9 Add the missing formats and the new explanation | One list of rules, used everywhere; changing live data without downtime | Valid samples of all 11 formats pass; the last three fail without a passage; all 64 questions convert with no text lost |
| [ ] | 4.10 Check formats on ingestion | Rejecting bad data at the door | A misspelled format stops the load and nothing is written |
| [ ] | 4.11 Show the new formats and explanations | Designing for long text on a phone | One sample of each displays properly at phone width; each note stays with its option after shuffling |

## Step 5: More questions
Repeat this small loop for each batch. For units 9-30, the beta launch checklist replaces it.

| | Substep | Works when |
|---|---|---|
| [ ] | 5.1 Write one unit | `validate.py` passes; every grammar point is covered |
| [ ] | 5.2 Check it independently | The checker agrees with the key, or we fix the question |
| [ ] | 5.3 Load and play it | You finish the round and nothing feels wrong |
| [ ] | 5.4 Next batch | Quality report has no new gaps |

## Step 6: Search (retrieval)

| | Substep | Idea to learn | Works when |
|---|---|---|---|
| [ ] | 6.1 Write the exam first | Golden queries: a question and the item it should find | 50 queries, reviewed by you |
| [ ] | 6.2 Keyword search | Full-text search and ranking | First hit@5 and MRR scores recorded |
| [ ] | 6.3 Embeddings (needs a Voyage key) | Turning meaning into numbers | All chunks have a vector; a second run embeds 0 |
| [ ] | 6.4 Meaning search | Cosine similarity | Scores recorded next to 6.2 |
| [ ] | 6.5 Combine both | Reciprocal Rank Fusion | Compared with 6.2 and 6.4 on the same queries |
| [ ] | 6.6 Rerank | A slower, more careful second look | Kept only if the scores improve enough to justify it |

## Step 7: Login, then the tutor

| | Substep | Idea to learn | Works when |
|---|---|---|---|
| [ ] | 7.1 Login | Tokens and how the API checks them | A fake or expired token is refused |
| [ ] | 7.2 Keep earlier progress | Moving device answers to an account | Your anonymous score survives login |
| [ ] | 7.3 Cost guards **before** any live AI | Limits belong in code, not in prompts | Tests show the daily cap and monthly stop work |
| [ ] | 7.4 Tutor answers with sources | Grounding and citations | Every answer cites a real chunk, or says it isn't in the notes |
| [ ] | 7.5 Measure the answers | Faithfulness | Scores recorded; unsupported claims reviewed |
| [ ] | 7.6 Security review | Prompt injection, key handling | No blocking findings |

## Step 8: Mock tests, mistakes drill, polish

| | Substep | Works when |
|---|---|---|
| [ ] | 8.1 Decide where mock questions live | They aren't readable in the public repo |
| [ ] | 8.2 N5 mock test | Timed sections, no feedback until the end, correct score |
| [ ] | 8.3 Mistakes drill and review dates | A wrong answer comes back on the right day |
| [ ] | 8.4 Progress page | Numbers match the database |
| [ ] | 8.5 Final audit | No secrets, private data or open licence questions |

---

## Step 9: AI-native delivery
The rule behind this step: **AI proposes, tests and evals decide, and a human approves production.**

| | Substep | Idea to learn | Works when |
|---|---|---|---|
| [ ] | 9.1 Spec before code | Agents do better with acceptance criteria than with vague requests | Each feature has a short spec, and its tests trace back to it |
| [ ] | 9.2 AI review on every PR | A second reader that hasn't seen the author's reasoning | A bug planted on purpose is caught; cost per review is recorded |
| [ ] | 9.3 Protected `main` | AI can't approve its own work | Merging needs green CI and your approval |
| [ ] | 9.4 Deploy pipeline | Merge, migrate, deploy, smoke test, in that order | A failed smoke test is reported, and a rollback has been practised once |
| [ ] | 9.5 Eval gate (after Step 6) | Prompts and models need regression tests too | A PR that makes search worse is blocked |
| [ ] | 9.6 Question factory (with Step 5) | Generator, independent checker, human approval | A run opens a PR, stays under its budget and reports its cost |
| [ ] | 9.7 Tracing (with Step 7) | Seeing tokens, cost, speed and sources per answer | Every live AI call appears in Langfuse with its cost |
| [ ] | 9.8 Failure triage | An agent reads logs and proposes a fix, but can't deploy it | A broken build gets a useful diagnosis on the PR |
| [ ] | 9.9 Our own MCP server | Exposing the curriculum as tools to any AI client | Claude and Codex can both look up a grammar point, read-only |
| [ ] | 9.10 Portfolio case study | Showing evidence, not claims | README shows measured scores and costs, and says what AI did and what you did |

---

## Order and deadline
The public beta is due by the end of 3 January 2027, with the scope in the launch checklist. After it,
quality and understanding come first again and there is no fixed date: 4.9-4.11, then the rest of
Step 3, 9.1-9.4, and Step 5 onwards.
