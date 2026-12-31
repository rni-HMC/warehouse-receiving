# Deployment Guide — Hello World

This path deploys the **Warehouse Receiving** stack as two separate services:

| Service | Platform | What it runs |
|---|---|---|
| Frontend | Vercel | TanStack Start app from `landing/` |
| Backend | Render | FastAPI app from `backend/` |

The frontend shows the landing page and calls the backend's `/health` endpoint to prove end-to-end connectivity.

## What changed in this repo

- `backend/app/config.py` reads `CORS_ORIGINS` and `ENVIRONMENT` from env.
- `backend/app/main.py` adds FastAPI `CORSMiddleware`.
- `render.yaml` describes a Render native Python web service (no Docker/GHCR required for the hello-world).
- `landing/vite.config.ts` adds `nitro({ preset: "vercel" })`.
- `landing/package.json` adds `nitro` as a dev dependency.
- `landing/src/routes/index.tsx` fetches `VITE_BACKEND_URL/health` on page load and displays the response.
- `.env.example` and `landing/.env.example` document the required variables.

## Prerequisites

- A GitHub account (free).
- A Vercel account (free Hobby tier).
- A Render account (free tier).
- `git` and `ssh`/`https` push access configured.

## Step 1 — Create the GitHub repo and push

Run these commands locally. Replace `YOUR_GITHUB_USER` with your actual GitHub username/org.

```bash
cd ~/projects/warehouse-receiving

# Add the remote (do NOT create the repo through the GitHub CLI unless you want to).
# Create an empty public repo named `warehouse-receiving` on GitHub first, then:
git remote add origin git@github.com:YOUR_GITHUB_USER/warehouse-receiving.git

# Push the current main branch
git push -u origin main
```

> Do not create the repo via an API call or push anywhere other than the remote you intend the user to own.

## Step 2 — Deploy the backend on Render

Render Blueprints let you deploy from `render.yaml`.

1. In the Render dashboard, click **New +** → **Blueprint**.
2. Connect the GitHub repo you just pushed.
3. Render reads `render.yaml` and proposes:
   - Web service `warehouse-receiving-api`
   - Build command: `pip install -e .`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Set the environment variables in the Render dashboard for the service:
   - `CORS_ORIGINS` — comma-separated list of origins that will call the API. At minimum add your Vercel production URL once you have it, plus any preview URLs you want to allow. Example:
     ```
     https://warehouse-receiving.vercel.app,https://warehouse-receiving-git-main-youruser.vercel.app,http://localhost:8080
     ```
   - `DATABASE_URL` (optional for this hello-world) — `/health` does not touch the database. To use `/v1/ping` or webhooks, provision a Postgres instance (Render PostgreSQL, Neon free tier, Supabase, etc.) and set its connection string. Use the `postgresql+psycopg://` dialect.
5. Click **Apply** and wait for the deploy.
6. Note the service URL: `https://warehouse-receiving-api.onrender.com` (or similar).

### Verify the backend

```bash
curl https://warehouse-receiving-api.onrender.com/health
# Expected: {"status":"ok"}
```

## Step 3 — Connect Vercel to the frontend

1. In the Vercel dashboard, click **Add New...** → **Project**.
2. Import the same GitHub repo.
3. Under **Framework Preset**, Vercel should auto-detect **TanStack Start**. If it does not, select it manually or pick **Vite**.
4. Set **Root Directory** to `landing`.
5. Set the build environment variable:
   - `VITE_BACKEND_URL` = the Render backend URL from Step 2, without a trailing slash.
     Example: `https://warehouse-receiving-api.onrender.com`
6. Click **Deploy**.

Vercel will run `bun install && bun run build`. The `nitro({ preset: "vercel" })` plugin produces a `.vercel/output` bundle that Vercel serves.

### Vercel preview URLs

Vercel generates preview URLs for every branch and PR (e.g. `https://warehouse-receiving-git-feature-youruser.vercel.app`). Add those origins to the backend's `CORS_ORIGINS` env var on Render so previews can also call the backend.

## Step 4 — Verify the frontend calls the backend

Open the Vercel production URL. You should see:

- "Warehouse Receiving" heading.
- "Hello world from the landing page."
- A line like `backend says: {"status":"ok"}`.

If the backend line shows "unreachable", check:

1. Browser DevTools → Network tab for the `/health` request.
2. The `VITE_BACKEND_URL` used during the Vercel build matches your Render URL.
3. Render's `CORS_ORIGINS` includes your Vercel origin.

## Environment variables reference

| Variable | Set on | Purpose |
|---|---|---|
| `VITE_BACKEND_URL` | Vercel build env | Base URL the browser uses to reach the FastAPI backend. Must start with `VITE_` to be exposed to Vite/TanStack Start. |
| `CORS_ORIGINS` | Render runtime env | Comma-separated list of origins allowed by FastAPI CORS. Must include every Vercel deployment URL you want to allow. |
| `DATABASE_URL` | Render runtime env | Postgres connection string. Required only for endpoints that use the database (`/v1/ping`, webhooks). |
| `ENVIRONMENT` | Render runtime env | `production` in production. Defaults to `development`. |

## Local development after these changes

Backend:

```bash
cd backend
cp ../.env.example .env
# edit .env if needed, then:
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Frontend:

```bash
cd landing
cp .env.example .env
# VITE_BACKEND_URL defaults to http://localhost:8000
bun install
bun run dev
```

Open `http://localhost:8080` and confirm it calls `http://localhost:8000/health`.

## Optional: Docker + GHCR + Render deploy hooks

For CI/CD-driven deploys, the repo already contains `.github/workflows/backend.yml` and a `backend-image` Nix package. To use that path later:

1. Replace every `<org>` placeholder in `.github/workflows/backend.yml`, `render.yaml`, and `nix/deploy.nix` with your GitHub org/user.
2. Set GitHub secrets `GHCR_PAT` and `RENDER_DEPLOY_HOOK_URL`.
3. Switch `render.yaml` back to `runtime: image` and point `image.url` at your GHCR image.

The hello-world path in this guide avoids needing those secrets.

## Cost summary

- GitHub public repo: free.
- Vercel Hobby: free.
- Render free web service: free (spins down after inactivity; cold starts ~30 s).
- Postgres: not required for `/health` hello-world. For a real database, use a free tier such as Neon or Supabase, or Render's paid PostgreSQL.
