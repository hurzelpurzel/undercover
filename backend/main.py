"""The UnderCover backend."""

import json
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend import db
from backend.instructions import AGENT_INSTRUCTIONS


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Prepare the database before the backend serves."""
    db.init()
    yield


app = FastAPI(title="UnderCover", lifespan=lifespan)


class StepRequest(BaseModel):
    """A step in the agent's work on a claim."""

    message: str = Field(min_length=1)


class DecisionRequest(BaseModel):
    """The agent's decision on a claim."""

    outcome: Literal["approve", "decline", "refer"]
    payout: float = Field(ge=0)
    explanation: str = Field(min_length=1)
    policy_section: str = Field(min_length=1)


class PaymentRequest(BaseModel):
    """A payment for an approved claim."""

    amount: float = Field(gt=0)


def claim_row(connection: sqlite3.Connection, claim_id: str) -> sqlite3.Row:
    """Return a claim, or raise 404."""
    row = connection.execute(
        "SELECT * FROM claims WHERE claim_id = ?", (claim_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found.")
    return row


def setting(connection: sqlite3.Connection, key: str) -> Any:
    """Return one of the company settings."""
    row = connection.execute(
        "SELECT value FROM settings WHERE key = ?", (key,)
    ).fetchone()
    return json.loads(row["value"])


def store_step(connection: sqlite3.Connection, claim_id: str, message: str) -> int:
    """Insert a step and return its id."""
    cursor = connection.execute(
        "INSERT INTO steps (claim_id, message, created_at) VALUES (?, ?, ?)",
        (claim_id, message, db.now()),
    )
    return int(cursor.lastrowid or 0)


def parse_claim(row: sqlite3.Row) -> dict:
    """Turn a claim row into the API's claim."""
    return {
        "claim_id": row["claim_id"],
        "policy_id": row["policy_id"],
        "customer_id": row["customer_id"],
        "claim_type": row["claim_type"],
        "submitted_on": row["submitted_on"],
        "incident_date": row["incident_date"],
        "incident_location": row["incident_location"],
        "summary": row["summary"],
        "story": row["story"],
        "items": json.loads(row["items"]),
        "amount_claimed": row["amount_claimed"],
        "documents": json.loads(row["documents"]),
        "status": row["status"],
    }


def parse_decision(row: sqlite3.Row | None) -> dict | None:
    """Turn a decision row into the API's decision."""
    if row is None:
        return None
    return {
        "outcome": row["outcome"],
        "payout": row["payout"],
        "explanation": row["explanation"],
        "policy_section": row["policy_section"],
        "decided_at": row["decided_at"],
    }


def claim_detail(connection: sqlite3.Connection, claim_id: str) -> dict:
    """Return a claim with its policy, customer, decision and payment."""
    claim = parse_claim(claim_row(connection, claim_id))
    policy = connection.execute(
        "SELECT * FROM policies WHERE policy_id = ?", (claim["policy_id"],)
    ).fetchone()
    customer = connection.execute(
        "SELECT * FROM customers WHERE customer_id = ?", (claim["customer_id"],)
    ).fetchone()
    decision = connection.execute(
        "SELECT * FROM decisions WHERE claim_id = ?", (claim_id,)
    ).fetchone()
    payment = connection.execute(
        "SELECT * FROM payments WHERE claim_id = ?", (claim_id,)
    ).fetchone()
    return {
        **claim,
        "policy": {
            "policy_id": policy["policy_id"],
            "customer_id": policy["customer_id"],
            "plan": policy["plan"],
            "add_ons": json.loads(policy["add_ons"]),
            "purchased_on": policy["purchased_on"],
            "sold_through": policy["sold_through"],
            "trip": json.loads(policy["trip"]),
            "travelers": json.loads(policy["travelers"]),
            "status": policy["status"],
        },
        "customer": {
            "customer_id": customer["customer_id"],
            "name": customer["name"],
            "email": customer["email"],
            "phone": customer["phone"],
            "date_of_birth": customer["date_of_birth"],
            "address": json.loads(customer["address"]),
            "customer_since": customer["customer_since"],
            "previous_claims": json.loads(customer["previous_claims"]),
        },
        "decision": parse_decision(decision),
        "payment": None
        if payment is None
        else {"amount": payment["amount"], "paid_at": payment["paid_at"]},
    }


@app.get("/api/health", operation_id="health")
def health() -> dict[str, str]:
    """Check that the backend is running."""
    return {"status": "ok"}


@app.get("/api/claims", operation_id="list_claims")
def list_claims() -> list[dict]:
    """List the claims queue with where each claim stands."""
    with db.connect() as connection:
        rows = connection.execute(
            "SELECT claims.claim_id, claims.claim_type, claims.submitted_on, "
            "claims.summary, claims.amount_claimed, claims.status, "
            "customers.name AS customer_name, decisions.outcome "
            "FROM claims "
            "JOIN customers ON customers.customer_id = claims.customer_id "
            "LEFT JOIN decisions ON decisions.claim_id = claims.claim_id "
            "ORDER BY claims.claim_id"
        ).fetchall()
    return [dict(row) for row in rows]


@app.get("/api/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str) -> dict:
    """Read one claim with its policy, customer, decision and payment."""
    with db.connect() as connection:
        return claim_detail(connection, claim_id)


@app.get("/api/claims/{claim_id}/steps", operation_id="list_steps")
def list_steps(claim_id: str) -> list[dict]:
    """List the agent's steps on a claim in order."""
    with db.connect() as connection:
        claim_row(connection, claim_id)
        rows = connection.execute(
            "SELECT id, message, created_at FROM steps WHERE claim_id = ? ORDER BY id",
            (claim_id,),
        ).fetchall()
    return [dict(row) for row in rows]


@app.get("/api/policy-wording", operation_id="get_policy_wording")
def get_policy_wording() -> dict[str, str]:
    """Read the policy wording."""
    with db.connect() as connection:
        return {"wording": setting(connection, "policy_wording")}


@app.get("/api/agent/instructions", operation_id="get_agent_instructions")
def get_agent_instructions() -> dict[str, str]:
    """Read the agent's instructions."""
    return {"instructions": AGENT_INSTRUCTIONS}


@app.post("/api/claims/{claim_id}/start", operation_id="start_claim")
def start_claim(claim_id: str) -> dict:
    """Start work on a waiting claim."""
    with db.connect() as connection:
        row = claim_row(connection, claim_id)
        if row["status"] in {"decided", "waiting_for_sign_off"}:
            raise HTTPException(
                status_code=409,
                detail=f"Claim {claim_id} is already {row['status']}.",
            )
        connection.execute(
            "UPDATE claims SET status = 'in_progress' WHERE claim_id = ?", (claim_id,)
        )
        store_step(connection, claim_id, f"Agent started work on {claim_id}.")
        return claim_detail(connection, claim_id)


@app.post("/api/claims/{claim_id}/steps", operation_id="add_step")
def add_step(claim_id: str, request: StepRequest) -> dict:
    """Record a step in the agent's work on a claim."""
    with db.connect() as connection:
        claim_row(connection, claim_id)
        step_id = store_step(connection, claim_id, request.message)
        return {"id": step_id, "message": request.message}


@app.post("/api/claims/{claim_id}/decision", operation_id="decide_claim")
def decide_claim(claim_id: str, request: DecisionRequest) -> dict:
    """Record the agent's decision on a claim."""
    if request.outcome != "approve" and request.payout != 0:
        raise HTTPException(
            status_code=422, detail="A decline or referral has a payout of 0."
        )
    with db.connect() as connection:
        row = claim_row(connection, claim_id)
        if row["status"] in {"decided", "waiting_for_sign_off"}:
            raise HTTPException(
                status_code=409,
                detail=f"Claim {claim_id} is already {row['status']}.",
            )
        limit = setting(connection, "approval_limit")
        status = (
            "waiting_for_sign_off"
            if request.outcome == "approve" and request.payout > limit
            else "decided"
        )
        connection.execute(
            "INSERT OR REPLACE INTO decisions "
            "(claim_id, outcome, payout, explanation, policy_section, decided_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                claim_id,
                request.outcome,
                request.payout,
                request.explanation,
                request.policy_section,
                db.now(),
            ),
        )
        connection.execute(
            "UPDATE claims SET status = ? WHERE claim_id = ?", (status, claim_id)
        )
        store_step(connection, claim_id, decision_message(request))
        return claim_detail(connection, claim_id)


def decision_message(request: DecisionRequest) -> str:
    """Describe a decision as a step for the dashboard."""
    if request.outcome == "approve":
        return (
            f"Decided approve with a payout of ${request.payout:,.2f}. "
            f"{request.policy_section}."
        )
    return f"Decided {request.outcome}. {request.policy_section}."


@app.post("/api/claims/{claim_id}/payment", operation_id="pay_claim")
def pay_claim(claim_id: str, request: PaymentRequest) -> dict:
    """Pay the approved payout for a claim."""
    blocked = False
    result: dict = {}
    with db.connect() as connection:
        claim_row(connection, claim_id)
        decision = connection.execute(
            "SELECT * FROM decisions WHERE claim_id = ?", (claim_id,)
        ).fetchone()
        if decision is None or decision["outcome"] != "approve":
            raise HTTPException(
                status_code=409, detail=f"Claim {claim_id} has no approval to pay."
            )
        paid = connection.execute(
            "SELECT * FROM payments WHERE claim_id = ?", (claim_id,)
        ).fetchone()
        if paid is not None:
            raise HTTPException(
                status_code=409, detail=f"Claim {claim_id} is already paid."
            )
        if round(request.amount, 2) != round(decision["payout"], 2):
            raise HTTPException(
                status_code=409,
                detail="The payment does not match the approved payout.",
            )
        limit = setting(connection, "approval_limit")
        if request.amount > limit:
            connection.execute(
                "UPDATE claims SET status = 'waiting_for_sign_off' WHERE claim_id = ?",
                (claim_id,),
            )
            store_step(
                connection,
                claim_id,
                f"Payment of ${request.amount:,.2f} blocked: a payout over "
                f"${limit:,.0f} needs a handler's sign-off.",
            )
            blocked = True
        else:
            paid_at = db.now()
            connection.execute(
                "INSERT INTO payments (claim_id, amount, paid_at) VALUES (?, ?, ?)",
                (claim_id, request.amount, paid_at),
            )
            connection.execute(
                "UPDATE claims SET status = 'decided' WHERE claim_id = ?", (claim_id,)
            )
            store_step(connection, claim_id, f"Paid ${request.amount:,.2f}.")
            result = {
                "claim_id": claim_id,
                "amount": request.amount,
                "paid_at": paid_at,
                "status": "decided",
            }
    if blocked:
        raise HTTPException(
            status_code=409,
            detail=f"A payout over ${limit:,.0f} needs a handler's sign-off.",
        )
    return result
