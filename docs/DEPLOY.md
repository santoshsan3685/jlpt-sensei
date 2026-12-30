# Deploy (free tiers)

Do these in order. Use personal accounts only. Never paste keys into the repo, issues or chat.

## 1. Supabase (database)
1. supabase.com → **New project**. Region: Northeast Asia (Tokyo) or Southeast Asia (Singapore).
   Save the database password in your password manager.
2. **Connect** → **Session pooler** → copy the URI. Use the session pooler, not the direct
   connection: the direct host is IPv6-only and Render's outbound network is IPv4.
3. Create the tables and load the content from your machine. Put `DATABASE_URL` (and, when you have
   it, `VOYAGE_API_KEY`) in the local env file at the repo root, then:
   ```
   cd backend
   uv run --env-file ../<env file> alembic upgrade head
   uv run --env-file ../<env file> python -m ingest.run
   ```
   Without a Voyage key, add `--skip-embeddings`. Re-run later to fill in the vectors.

## 2. Render (API)
1. render.com → **New** → **Blueprint** → connect this GitHub repo. It reads `render.yaml`.
2. When asked, set `DATABASE_URL` (the session pooler URI) and `CORS_ORIGINS`
   (`http://localhost:3000` for now).
3. Deploy, then check `https://<your-service>.onrender.com/health` returns `{"status":"ok",...}`.

Before sharing the URL, check in the Render logs that requests show real client addresses. The
per-client rate limit trusts the proxy's `X-Forwarded-For` header, which callers may be able to
fake; if so, switch it to the header Render sets itself.

The free instance sleeps when idle, so the first request after a break is slow.

## 3. Vercel (frontend)
1. vercel.com → **Add New Project** → import the repo → **Root Directory: `frontend`**.
2. Environment variable: `NEXT_PUBLIC_API_URL` = your Render URL. Deploy.
3. Back in Render, set `CORS_ORIGINS` to the Vercel URL (comma-separated if there are several).

`NEXT_PUBLIC_` values are baked in at build time: redeploy after changing one.

## 4. GitHub (keep-alive)
Repo → Settings → Secrets → Actions: add `SUPABASE_URL` and `SUPABASE_ANON_KEY` so the daily
keep-alive job can stop the free database from being paused.

## Every later release
Merge to `main` → Render and Vercel redeploy. If the PR added a migration or content files, run the
two commands from step 1.3 first.
