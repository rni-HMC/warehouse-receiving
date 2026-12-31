# Warehouse Receiving

Warehouse Receiving plus MCP and webhook scaffolding: an MCP server and an
incoming webhook receiver.

Carries over scaffold's infrastructure:

- **Nix** (flake-parts): uv2nix-built FastAPI backend, process-compose-managed Postgres
  dev/test stacks (services-flake), a `dockerTools` deploy image, bun2nix-hermetic
  TanStack Start landing page.
- **Backend**: spec-first OpenAPI + FastAPI + SQLAlchemy/Postgres.
- **Landing**: plain `@tanstack/react-start` + Tailwind + shadcn/ui shell.
- **CI/deploy**: GitHub Actions → GHCR → Render placeholder.

Plus:

- **MCP Streamable HTTP server** at `/mcp/` with one tool, `ping`.
- **Webhook receiver** at `POST /v1/webhooks/{source}` that persists payloads.

## Setup

```bash
nix develop .#backend
cp .env.example backend/.env
nix run .#dev-up
nix run .#init-db
```

> Note: the first `nix run .#dev-up` starts a Postgres dev server on port 5432.
> If you have a system Postgres already listening there, stop it first.

Start the backend manually:

```bash
cd backend
nix develop .#backend -c uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Tests

```bash
nix run .#test
```

Spins up an ephemeral Postgres and runs pytest — the sole supported test path.

## Try the MCP server

```bash
# initialize a session
curl -s -i -X POST http://localhost:8000/mcp/ \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"curl","version":"1.0"}}}'

# save the mcp-session-id header, then list tools and call ping
SESSION=...
curl -s -X POST http://localhost:8000/mcp/ \
  -H "Content-Type: application/json" \
  -H "mcp-session-id: $SESSION" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'

curl -s -X POST http://localhost:8000/mcp/ \
  -H "Content-Type: application/json" \
  -H "mcp-session-id: $SESSION" \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"ping","arguments":{}}}'
```

## Try the webhook receiver

```bash
curl -s -X POST http://localhost:8000/v1/webhooks/stripe \
  -H "Content-Type: application/json" \
  -d '{"type":"invoice.paid","id":"evt_123"}'
```

## Deploy

See [docs/DEPLOY.md](docs/DEPLOY.md) for a step-by-step hello-world deployment:
Vercel for the TanStack Start landing page and Render for the FastAPI backend.

## Renaming this into a real project

Search-and-replace `scaffold` as needed across `flake.nix`,
`nix/*.nix`, `backend/pyproject.toml`, `backend/app/config.py`, `landing/package.json`,
`.github/workflows/backend.yml`, and `render.yaml`. Fill in GHCR org/image and Render
deploy hook secret.
