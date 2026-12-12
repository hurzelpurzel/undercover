# Status

The backend is built. The agent and the dashboard are still the hello-world skeleton.

## Backend

FastAPI and SQLite, seeded from `data/`: 25 claims, 50 policies, 49 customers, the $1,000 approval limit and the policy wording. `uv run -m backend.seed` rebuilds it and the backend seeds an empty database on startup.

Operations, each with an `operation_id`, a one-line docstring and no optional inputs:

- `GET /api/claims`, `GET /api/claims/{claim_id}`, `GET /api/claims/{claim_id}/steps`
- `POST /api/claims/{claim_id}/start`, `POST /api/claims/{claim_id}/steps`
- `POST /api/claims/{claim_id}/decision`, `POST /api/claims/{claim_id}/payment`
- `GET /api/policy-wording`, `GET /api/agent/instructions`, `GET /api/health`

A claim is waiting, in progress, waiting for sign-off or decided. An approval over $1,000 goes to waiting for sign-off, and the payment operation refuses it even when the agent calls it directly.

## Agent

The UnderCover Agent in `agent/`, a LangChain `create_agent` on OpenRouter. It reads its instructions from the backend, starts a claim, reads the claim and the policy wording through the API, records a decision and pays an approval. Every tool call leaves a step on the claim.

- `uv run -m agent CLM-1001` works one claim.
- `uv run -m agent` works every waiting claim in queue order.
- The model is `openai/gpt-6-luna` with low reasoning, or the model in `MODEL_NAME`.

## Dashboard

The skeleton page in `dashboard/` still shows whether the backend is up.

## Commands

- `uv sync` and `npm install` install everything.
- `npm run dev` starts the backend on port 8000 and the dashboard on port 5173.
- `uv run -m backend.seed` resets the claims queue.
- `npm run check` runs every check.
