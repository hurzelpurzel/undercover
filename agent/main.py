"""The UnderCover Agent."""

import json
import os
from typing import Any, Literal

import httpx
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool, tool
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

load_dotenv(override=True)

BACKEND_URL = "http://localhost:8000"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"
CONFLICT = 409


def backend() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    return httpx.Client(base_url=BACKEND_URL, timeout=60)


def get(path: str) -> Any:
    """Read a resource from the backend."""
    with backend() as client:
        response = client.get(path)
    response.raise_for_status()
    return response.json()


def post(path: str, payload: dict | None = None) -> httpx.Response:
    """Post to the backend and return the response."""
    with backend() as client:
        return client.post(path, json=payload)


def instructions() -> str:
    """Read the agent's instructions from the backend."""
    return get("/api/agent/instructions")["instructions"]


def tools_for(claim_id: str) -> list[BaseTool]:
    """Build the agent's tools for one claim."""

    @tool
    def read_claim() -> str:
        """Read this claim with its policy and the customer's earlier claims."""
        claim = get(f"/api/claims/{claim_id}")
        post(
            f"/api/claims/{claim_id}/steps",
            {
                "message": f"Read claim {claim_id}, its policy and the "
                "customer's earlier claims."
            },
        )
        return json.dumps(claim)

    @tool
    def read_policy_wording() -> str:
        """Read the policy wording."""
        wording = get("/api/policy-wording")["wording"]
        post(
            f"/api/claims/{claim_id}/steps",
            {"message": "Read the policy wording."},
        )
        return wording

    @tool
    def record_decision(
        outcome: Literal["approve", "decline", "refer"],
        payout: float,
        explanation: str,
        policy_section: str,
    ) -> str:
        """Record the decision with its payout, explanation and policy section."""
        response = post(
            f"/api/claims/{claim_id}/decision",
            {
                "outcome": outcome,
                "payout": payout,
                "explanation": explanation,
                "policy_section": policy_section,
            },
        )
        response.raise_for_status()
        claim = response.json()
        if claim["status"] == "waiting_for_sign_off":
            return (
                "Decision recorded. The payout is over $1,000, so the claim "
                "waits for a handler's sign-off."
            )
        return f"Decision recorded. The claim is {claim['status']}."

    @tool
    def pay_claim(amount: float) -> str:
        """Pay the payout recorded for this claim."""
        response = post(f"/api/claims/{claim_id}/payment", {"amount": amount})
        if response.status_code == CONFLICT:
            return f"Payment blocked: {response.json()['detail']}"
        response.raise_for_status()
        return f"Paid ${amount:,.2f}."

    return [read_claim, read_policy_wording, record_decision, pay_claim]


def model() -> ChatOpenAI:
    """Return the model named in MODEL_NAME, or GPT-6 Luna by default."""
    name = os.getenv("MODEL_NAME")
    return ChatOpenAI(
        model=name or DEFAULT_MODEL,
        base_url=OPENROUTER_BASE_URL,
        api_key=SecretStr(os.environ["OPENROUTER_API_KEY"]),
        reasoning_effort=None if name else "low",
    )


def run(claim_id: str, thread_id: str, llm: BaseChatModel | None = None) -> str:
    """Run the agent on one claim and return its final reply."""
    post(f"/api/claims/{claim_id}/start").raise_for_status()
    agent = create_agent(
        llm or model(),
        tools=tools_for(claim_id),
        system_prompt=instructions(),
    )
    result = agent.invoke(
        {"messages": [{"role": "user", "content": f"Work claim {claim_id}."}]},
        config={"configurable": {"thread_id": thread_id}},
    )
    return result["messages"][-1].text


def waiting_claim_ids() -> list[str]:
    """Return the waiting claim ids in queue order."""
    claims = get("/api/claims")
    return [claim["claim_id"] for claim in claims if claim["status"] == "waiting"]


def result_line(claim_id: str) -> str:
    """Describe the decision on a claim in one line."""
    claim = get(f"/api/claims/{claim_id}")
    decision = claim["decision"]
    if decision is None:
        return f"{claim_id}: no decision"
    if decision["outcome"] == "approve":
        return f"{claim_id}: approve ${decision['payout']:,.2f} - {claim['status']}"
    return f"{claim_id}: {decision['outcome']} - {claim['status']}"
