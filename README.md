# agent-platform

Initial monorepo foundation for the Agent Platform control plane. This increment initializes the FastAPI API and React portal, loads team/user assignments from `config/teams.json`, exposes read-only team endpoints, and displays the team directory in the portal.

## Included

- `apps/api`: FastAPI application and a `modules/teams` vertical slice (schemas, repository, service, router).
- `apps/portal`: React + TypeScript + Vite portal with the Teams screen.
- `config/teams.json`: file-backed users, roles, team repositories, agents, and knowledge scopes.
- API endpoints: `GET /health`, `GET /api/v1/teams`, `GET /api/v1/teams/{team_id}`.

## Prerequisites

- Python 3.11+
- `uv`
- Node.js 20+ and npm

## Run locally (Linux)

From the repository root:

```bash
# API dependencies and lock file
uv sync --all-packages --all-extras

# Start API (terminal 1)
cd apps/api
uv run uvicorn agent_platform.main:app --reload --app-dir src
```

In a second terminal, from the repository root:

```bash
cd apps/portal
npm install
npm run dev
```

Open http://localhost:5173. API docs: http://localhost:8000/docs.

## Verify

```bash
cd apps/api
uv run --extra dev pytest
```

## Team configuration

Edit `config/teams.json`. The API validates the JSON structure and checks that every user's team exists. Restart the API after changing the file. The current implementation is intentionally read-only; it does not yet implement identity-provider authentication, authorization enforcement, team editing, database persistence, or tenant isolation. The portal is a UI client, not a security boundary.

## Architecture notes

The Teams module follows a small clean vertical slice: router → service → repository → JSON configuration. HTTP concerns stay in the router; data loading and validation stay in the repository; team aggregation stays in the service. Later increments can replace the JSON repository with PostgreSQL without changing the API contract or portal API client.
