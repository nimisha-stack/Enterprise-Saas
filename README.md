# AI Recruitment Agent — unified (one Vercel project)

Next.js frontend + FastAPI backend in a single deployable project. The API is
mounted under `/api` as one serverless function, so the frontend calls it on the
same origin — no separate backend URL, no CORS.

```
/                 Next.js app (root)
  app/            pages: dashboard, jobs, candidates, interviews, analytics, copilot, settings
  components/  lib/
  api/            FastAPI serverless function
    index.py      mounts app.main:app under /api
    app/  ats/    the backend package
    schema.sql    database schema
  requirements.txt  Python deps (root, for the function)
  vercel.json       routes /api/* to the function + a daily worker cron
```

## Deploy (free)

1. **GitHub** — push this folder as one repo.
2. **Supabase (free, includes pgvector)** — new project, run `api/schema.sql` in the
   SQL editor, then copy the **Transaction pooler** connection string (port 6543),
   add your password and `?sslmode=require`.
3. **Vercel** — import the repo (one project). Vercel detects Next.js and the
   Python function automatically. Add env vars:
   - `DATABASE_URL` = the Supabase pooler string
   - `AUTH_MODE` = `dev`
   - `NEXT_PUBLIC_DEV_TOKEN` = `org:org-demo;user:user-demo;role:admin;email:you@fieldassist.com`
   - `LLM_PROVIDER` = `openai` (or `anthropic`, or leave empty for the stub scorer)
   - `OPENAI_API_KEY` = `sk-...`  ·  `OPENAI_MODEL` = `gpt-4o-mini` (default)
   - `ANTHROPIC_API_KEY` = `sk-ant-...` (only if using Claude)
   - `NEXT_PUBLIC_API_BASE` = `/api` (default; only change if the API is elsewhere)
4. **Deploy.** Frontend at `/`, API at `/api` (docs at `/api/docs`, health at `/api/health`).

## Local dev

```
npm install && npm run dev          # frontend on :3000 (uses mock data if API is down)
# in another terminal, the API:
cd api && pip install -r ../requirements.txt && PYTHONPATH=. uvicorn index:app --port 8000
```

## Notes

- **Background worker**: Vercel free can't run an always-on loop, so `vercel.json`
  pings `/api/tasks/tick` once daily to send queued emails + reminders. Set
  `CRON_SECRET` and `SMTP_*` to actually deliver mail; for more frequent ticks use a
  free pinger (cron-job.org) against `/api/tasks/tick`.
- **Supabase free** pauses the DB after 7 days idle — resume it from the dashboard.
- If the deploy hits a function-size limit, remove `python-jose[cryptography]` from
  `requirements.txt` (only needed for real OAuth; `AUTH_MODE=dev` doesn't use it).

## Going from demo to production

Already in the code:
- **LLM provider switch** — set `LLM_PROVIDER=openai` + `OPENAI_API_KEY` to use ChatGPT,
  or `anthropic` + `ANTHROPIC_API_KEY` for Claude. Calls retry on transient errors and
  repair malformed JSON.
- **Résumé parsing** — `app/services/resume_parser.py` extracts text from PDF/DOCX.

What you must still do for real use (not just code):
1. **Real login** — switch `AUTH_MODE=oidc` and validate JWTs from an identity provider.
   Supabase Auth (you already have Supabase) is the easiest fit; set `OAUTH_ISSUER`,
   `OAUTH_AUDIENCE`, and the org/role claim names, and add a login page on the frontend.
2. **Validate against the live database** — run a real screening end to end on Supabase
   and watch the Vercel logs; the SQL is written to the schema but should be exercised
   with real rows before trusting it.
3. **Connect a real ATS** — put live Freshteam credentials in an integration row and
   confirm the field mappings against your tenant.
4. **Always-on worker** — Vercel free runs the email/reminder tick once daily. For
   real-time email + reminders, run `worker.py` on an always-on host (Render/Railway/Fly)
   or hit `/api/tasks/tick` every few minutes from an external scheduler.
5. **Secrets + security** — rotate the Supabase password, set a strong `CRON_SECRET`,
   keep keys only in Vercel env (never in git), and review tenant isolation before
   onboarding multiple organizations.
