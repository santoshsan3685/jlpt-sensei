# Review rules (used by Claude Code Review and human reviewers)

Flag as **blocking**:
1. Any file under `data/private/`, any textbook text, or textbook character names in content/tests.
2. Secrets, API keys, tokens, or `.env` files.
3. A new LLM call at request time in practice/mock-test paths (these must read pre-generated data).
4. A new live LLM call without: model choice justified, prompt caching where possible,
   rate limit / budget check, and cost logging.
5. LLM output used without schema validation.
6. User's BYOK key logged, stored server-side, or sent anywhere except the Anthropic API.
7. Missing tests for new endpoints or services.

Flag as **suggestion**: naming, duplicated logic, missing types, accessibility issues on mobile,
N+1 queries, missing indexes on columns used in filters.

Keep reviews short. Group by file. No praise-only comments.
