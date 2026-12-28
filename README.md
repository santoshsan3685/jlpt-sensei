# JLPT Sensei AI

Free, open-source, AI-native JLPT practice (N5 → N2) — vocabulary, kanji, grammar and reading.
Built on Claude: multi-agent question factory, multimodal RAG tutor with citations, and evals in CI.

> 🚧 Under active development. See [docs/PLAN.md](docs/PLAN.md) for the roadmap.

## Highlights (planned for v1)
- Practice by level and section, with an explanation for every wrong answer
- Timed mock tests in the real JLPT section format
- AI tutor that answers grammar questions and cites its sources
- Mistake history and "practise my mistakes"
- Free to use; bring your own Anthropic key for unlimited tutor chats

## Stack
Next.js · FastAPI (Python) · Supabase Postgres + pgvector · Claude API + Claude Agent SDK ·
Voyage AI · GitHub Actions

## How it is built
This repo is developed with Claude Code. The `.claude/` folder contains the project's skills,
subagents and hooks; `.github/workflows/` runs CI, evals, PR review and the content factory.

## Run locally
Needs Docker, [uv](https://docs.astral.sh/uv/) and Node 22.

```
docker compose up -d db
cd backend && uv sync && uv run alembic upgrade head
uv run python -m ingest.run --skip-embeddings   # no API keys needed
uv run uvicorn app.main:app --reload            # http://localhost:8000
cd ../frontend && npm ci && npm run dev         # http://localhost:3000, in a second terminal
```

Practice works without any API key. To deploy, see [docs/DEPLOY.md](docs/DEPLOY.md).

## Content & licences
Questions are original or derived from open datasets (see [data/open/LICENSES.md](data/open/LICENSES.md)).
No textbook content is included in this repository.

## License
Code: add a LICENSE file (MIT or Apache-2.0) when creating the GitHub repo.
