# Status

The pilot is built: the backend, the dashboard and the UnderCover Agent. It works the claims queue from the command line, and the dashboard shows every claim, its decision and the agent's steps.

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

React, Vite and TypeScript, read only, at localhost:5173.

- `/` is the claims queue, refreshed every two seconds, with each claim's status and decision.
- `/claims/:claimId` is the claim in full: the story, the items, the documents, the policy and customer, the decision with its reasons, the payment, and the agent's steps. It refreshes every 1.5 seconds while open.
- The brand's light and dark colours, Instrument Sans, Instrument Serif and JetBrains Mono.

## Commands

- `uv sync` and `npm install` install everything.
- `npm run dev` starts the backend on port 8000 and the dashboard on port 5173.
- `uv run -m backend.seed` resets the claims queue.
- `npm run check` runs every check, including the end-to-end tests.
- `npm run e2e` runs only the end-to-end tests. They start their own backend on port 8001 with a fresh database in `e2e/` and their own dashboard on port 5174, so they never touch the development database or call a model.
