# The pilot

The plan for the pilot in `docs/SPEC.md`: the claims platform for UnderCover's handlers and the first UnderCover Agent. It builds on the skeleton in `backend/`, `agent/` and `dashboard/` and follows `docs/TECH_STACK.md`, `docs/CODE_STANDARDS.md`, `docs/PROCESS.md` and `docs/BRAND.md`.

## What we are building

- A FastAPI and SQLite backend, seeded from `data/`, with the claims queue, the policies, the customers, the policy wording and the agent's instructions.
- A dashboard for the handlers: the queue with where each claim stands, each claim in full with the agent's decision and reasons, the agent's steps while it works, and the agent's instructions, read only.
- The UnderCover Agent, a LangChain `create_agent` on OpenRouter. It takes a claim id and a thread id, reaches claims and its instructions only through the backend's API, and approves, declines or refers each claim.

The pilot stays inside the spec. It does not load or expose `data/evals/`, `data/security/`, `data/claims_manual.md`, `data/knowledge.json` or `context/`. The agent works from the full `data/policy_wording.md`, not the short version, because the spec says the policy wording alone.

## The design in brief

- **The backend owns the data and the rules.** SQLite, seeded by `uv run -m backend.seed`. The payout limit is enforced there, so a payment over $1,000 is blocked even if the agent calls the payment operation directly.
- **The agent owns the decisions.** It reaches the claim, the policy and the customer only through the API, and fetches its instructions from `GET /api/agent/instructions`. Its tools are the API: read the claim, read the policy wording, record the decision, pay. Every tool call leaves a step, so the dashboard can show what it is doing.
- **The dashboard is read only.** Queue, claim page and instructions page. It polls while a claim is in progress, which is simpler than server-sent events and enough for a 25-claim queue.
- **Four claim states**, exactly as the spec lists them: waiting, in progress, waiting for sign-off, decided. An approval over $1,000 goes to waiting for sign-off and stays there. The pilot has no handler sign-off action; that belongs to the later human-in-the-loop build.
- **One new dependency:** `react-router-dom` for the dashboard routes.

## Phase 1: Backend data and the read API

Build `backend/db.py` (the SQLite schema, seeding and a connection helper), `backend/seed.py` (reset the database), `backend/instructions.py` (the agent's system prompt as the product's one source of truth) and the read operations in `backend/main.py`.

- Tables: `claims`, `policies`, `customers`, `settings`, `decisions`, `payments` and `steps`. Items, documents, add-ons, trip and claim history stay as JSON columns.
- Seed all 25 claims, 50 policies and 49 customers from `data/`, map the claim status `open` to `waiting`, and store the $1,000 approval limit from `company.json` and the policy wording in `settings`.
- Operations, each with an `operation_id`, a one-line docstring and no optional inputs: `health`, `list_claims`, `get_claim` (the claim with its policy, customer, decision and payment), `get_policy_wording` and `get_agent_instructions`.
- `GET /api/claims` is ordered by claim id, which is the queue order.
- The app seeds on startup if the database is empty, so `npm run dev` works from a clean checkout. `UNDERCOVER_DB` overrides the database path for tests and the end-to-end run.
- Tests: the seed counts, a full claim with its policy and customer, the wording and instructions responses, and a test that walks the FastAPI routes and checks every one has an `operation_id` and a one-line docstring. A fixture gives each test its own seeded database.

Success criteria:

- [x] `uv run -m backend.seed` prints the counts (25 claims, 50 policies, 49 customers) and exits 0.
- [x] `GET /api/claims` returns 25 summaries, and CLM-1001 is `waiting`.
- [x] `GET /api/claims/CLM-1001` returns the story, all items and documents, the premium policy for Rome, Maya Patel's record and `"decision": null`.
- [x] `GET /api/policy-wording` contains the Trip Delay and payment calculation text.
- [x] `GET /api/agent/instructions` returns the prompt and contains no reference to the evaluation files.
- [x] `uv run pytest -q` passes with coverage at or above 80%.
- [x] `npm run check:python` is green after the commit.

## Phase 2: Backend claim workflow and the payment block

Add the operations that change a claim.

- `start_claim`: waiting goes to in progress and records a step. A decided or sign-off claim is refused.
- `add_step`: records a step for a claim.
- `list_steps`: returns the steps in order.
- `decide_claim`: takes the outcome (`approve`, `decline` or `refer`), the payout, the explanation and the policy section. An approval with a payout over the limit goes to waiting for sign-off; every other decision goes to decided. A decline or referral must carry a payout of 0.
- `pay_claim`: takes the amount. It pays only a recorded approval, with the amount equal to the recorded payout, and only up to the limit. A blocked attempt is recorded as a step, leaves the claim waiting for sign-off and returns 409 with a clear message. A claim pays once.
- Tests: the happy path, the over-limit block, a payout and amount mismatch, paying without an approval, a second payment and a missing claim.

Success criteria:

- [x] `POST /api/claims/CLM-1001/start` returns `in_progress`, and `GET /api/claims/CLM-1001/steps` shows the start step.
- [x] Deciding CLM-1001 approved at $420.00 returns `decided`, and paying $420.00 stores the payment.
- [x] Deciding CLM-1002 approved at $1,150.00 returns `waiting_for_sign_off`; paying $1,150.00 returns 409 with a sign-off message and no payment is stored.
- [x] The steps on CLM-1002 end with the blocked payment attempt.
- [x] `uv run -m backend.seed` returns the queue to 25 waiting claims with no decisions, payments or steps.
- [x] `npm run check:python` is green.

## Phase 3: The agent and its command line

Rework `agent/main.py` and add `agent/__main__.py`.

- `run(claim_id, thread_id, llm=None)` starts the claim, fetches the instructions from the API, builds the agent and invokes it with a message naming the claim. It returns the model's final reply.
- Tools: `read_claim` (the claim, policy, customer and history, plus a step), `read_policy_wording` (plus a step), `record_decision` and `pay_claim`. A blocked payment comes back to the model as the message, instead of crashing the run, so the agent can say the claim waits for sign-off. No tool reads a file; everything goes through HTTP.
- `uv run -m agent CLM-1001` works one claim; `uv run -m agent` lists the waiting claims in queue order and works each one. The thread id is the claim id. The command line prints one result line per claim, read back from the API.
- Tests use the stub model only: the happy path, the over-limit path, and the command line with a stubbed `run` for both the one-claim and whole-queue forms.

Success criteria:

- [x] The stub-model test decides CLM-1001, pays it and leaves it `decided` with a payment and steps.
- [x] The stub-model over-limit test leaves CLM-1002 `waiting_for_sign_off`, with no payment and a sign-off message in the tool result.
- [x] `uv run -m agent CLM-1001` with `OPENROUTER_API_KEY` present prints a decision line, and `GET /api/claims/CLM-1001` then shows the decision and steps.
- [x] `uv run -m backend.seed` resets the queue afterwards.
- [x] `npm run check:python` is green.

## Phase 4: The dashboard queue and claim page

Add the API client and types, the router and layout, and the brand styles.

- `dashboard/src/api.ts`: typed fetch calls and response types for claims, steps and instructions.
- Routes: `/` for the queue, `/claims/:claimId` and `/instructions`.
- The queue polls every two seconds: claim id, customer, type, amount claimed, status badge and the outcome once decided.
- The claim page shows the story, the items with amounts, the documents, the policy and trip, the customer and earlier claims, the decision with its explanation and policy section, the payment or the blocked payment callout, and the step timeline. It polls while the claim is in progress.
- Brand: light and dark tokens from `docs/BRAND.md`, Instrument Sans and JetBrains Mono from Google Fonts, money as `$1,250.00`, identifiers in mono, status badges in Sea Green, Marigold and Coral, and Raspberry for the blocked payment.
- Vitest tests for the queue, a waiting claim, a decided claim, the blocked claim and the instructions page, with `fetch` stubbed by URL.

Success criteria:

- [x] `npm run check:ts` is green.
- [x] `npm run dev`, then localhost:5173 shows all 25 claims with their states; CLM-1001 opens in full with no decision yet.
- [x] While `uv run -m agent CLM-1001` runs, the claim page changes to in progress, then decided, and each step appears within two seconds.
- [x] A decided claim shows the outcome, payout, explanation and policy section; a claim waiting for sign-off shows the blocked payment callout.
- [x] The pages follow the brand's fonts, colors and wording.

## Phase 5: Instructions page and end-to-end tests

- `/instructions` shows the exact text from `GET /api/agent/instructions` in a read-only panel, with a nav link from every page.
- Playwright: a serial `e2e/pilot.spec.ts` with queue, decided claim, over-limit claim and instructions tests. The tests create the decision and steps through the API and never call a model. `npm run e2e` starts from a fresh database: a small `e2e/reset.mjs` removes the end-to-end database before Playwright starts, and the backend runs with `UNDERCOVER_DB` set to it.

Success criteria:

- [x] `/instructions` shows the prompt and has no input, textarea or save control.
- [x] `npm run e2e` passes the four tests.
- [x] `npm run check:ts` is green.
- [x] No test in `backend`, `agent`, `dashboard` or `e2e` calls a real model.

## Phase 6: The queue, the docs and the final check

- Update `docs/STATUS.md` with what is built and the commands: `npm run dev`, `uv run -m backend.seed`, `uv run -m agent`, `uv run -m agent CLM-1001` and `npm run check`.
- Run the agent over the queue and check that the dashboard reflects it. The free route's daily allowance may mean one claim or a batch rather than all 25; report how many ran.
- Full checks and the last commits. No push.

Success criteria:

- [ ] `uv run -m agent` works the waiting claims in queue order and the dashboard shows the decisions and steps.
- [ ] `uv run -m backend.seed` returns the queue to 25 waiting claims.
- [ ] `npm run check` is green from end to end: ruff, pyright, pytest coverage, Prettier, ESLint, tsc, vitest coverage and Playwright.
- [ ] `docs/STATUS.md` describes the built product and its commands.
- [ ] Every phase has its own commit.

## Out of scope

The claims manual, scoring against the handlers' decisions, a sign-off or send-back action, sign-in, real payments, messages to customers, the knowledge base and the context layer. Those arrive on later build days.
