---
name: add-api-endpoint
description: Add a new FastAPI endpoint to backend/ the project's way — schema, service, route, test, and frontend types. Use whenever a new API route is needed.
---

# Add an API endpoint

1. **Schema** — add request/response Pydantic models in `backend/app/schemas/<area>.py`.
2. **Service** — put the logic in `backend/app/services/<area>.py`. Services take a DB session
   and plain arguments; no FastAPI objects inside services.
3. **Route** — add a thin handler in `backend/app/api/routes/<area>.py`; register the router in
   `backend/app/main.py` if new. Use dependency injection for the DB session and current user.
4. **Auth & limits** — if the route calls Claude live, it MUST use the `require_user` dependency,
   the `tutor_rate_limit` dependency and the `budget_guard` dependency, and log cost.
5. **Test** — add `backend/tests/test_<area>.py` covering success, validation error and auth
   failure. Mock all external APIs (Anthropic, Voyage) — tests never call real APIs.
6. **Frontend types** — regenerate or update `frontend/lib/types.ts` and add a typed call in
   `frontend/lib/api.ts`.
7. Run `uv run pytest && uv run ruff check .` in `backend/` and fix failures before finishing.
