---
name: rag-eval
description: Run the full eval suite, compare the scores with the last saved run, flag any metric that dropped more than 3 points, explain the likely cause from the diff, and record the new scores. Use after changing prompts, retrieval, chunking, embeddings, reranking or models, and before merging those changes.
---

# RAG eval

Paths are relative to the repo root. Scores live in `backend/evals/history.json`.

## Before running
- If `backend/evals/run.py` does not exist yet, stop and say so. Never invent scores.
- This run calls live Claude and Voyage APIs and costs money. Tell the user and get a yes first,
  unless they have already approved this run.

## Steps
1. **Baseline** — read the last entry in `backend/evals/history.json`. If the file is missing or
   empty, this run becomes the baseline: skip steps 3 and 4.
2. **Run** — `cd backend && uv run python -m evals.run --all`. If it fails or a metric is missing,
   report the error and stop. Do not save a partial run.
3. **Compare** — show a table: metric, previous, new, change in points. Flag every metric that
   dropped by **more than 3 points**. One point is 0.01 on a 0–1 scale (hit@5 0.90 → 0.86 is a
   4-point drop). All metrics are higher-is-better: `hit_at_5`, `mrr`, `faithfulness`,
   `citation_validity`, `answer_key_agreement`.
4. **Explain drops** — for each flagged metric, read the changes since the baseline's commit:
   `git diff <baseline commit> -- backend data/open` (this includes uncommitted changes).
   Name the likely cause with file and line, and which failing eval cases support it. Look first at:
   - `hit_at_5`, `mrr` → chunking, embedding model or dims, filters, RRF, reranker, changed data
   - `faithfulness`, `citation_validity` → tutor prompt, model or effort, number of chunks sent
   - `answer_key_agreement` → question data, generation prompt, checker prompt or model

   Call it a likely cause, not a proven one. If nothing in the diff explains the drop, say so:
   LLM-judged metrics vary between runs, so suggest a re-run. Also say if the eval set itself
   changed, because the scores are then not directly comparable.
5. **Record** — append one entry to the JSON array, even when scores dropped. Never edit or delete
   earlier entries, and never lower the threshold to make a run pass.

   ```json
   {
     "date": "<ISO 8601 UTC>",
     "commit": "<git rev-parse --short HEAD>",
     "dirty": false,
     "models": {"tutor": "<model id>", "judge": "<model id>", "embedding": "<model>", "rerank": "<model>"},
     "scores": {"hit_at_5": 0.0, "mrr": 0.0, "faithfulness": 0.0, "citation_validity": 0.0, "answer_key_agreement": 0.0},
     "cost_usd": 0.0
   }
   ```

   Set `dirty` to `true` if there were uncommitted changes. Use the real values from the run, on a
   0–1 scale; use `null` for a cost the run did not report.

## Report
Start with the verdict: no regressions, or which metrics regressed. Then the table, the likely causes
and one suggested next step. Do not commit `history.json` unless asked.
