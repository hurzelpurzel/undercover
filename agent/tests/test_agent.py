import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

import agent.__main__ as cli
from agent import main

DECISION = {
    "outcome": "approve",
    "payout": 420.0,
    "explanation": "The crew problem canceled the flight and the delay is covered.",
    "policy_section": "Section 3, Trip Delay",
}


class StubModel(GenericFakeChatModel):
    """A chat model that gives scripted replies in place of a real model."""

    def bind_tools(self, tools, **kwargs):
        return self


def call(name: str, args: dict, call_id: str) -> AIMessage:
    """A scripted tool call."""
    return AIMessage(
        content="", tool_calls=[{"name": name, "args": args, "id": call_id}]
    )


@pytest.fixture
def agent_backend(client, monkeypatch):
    """Point the agent's HTTP client at a seeded test backend."""
    monkeypatch.setattr(main, "backend", lambda: client)
    return client


def test_run_decides_and_pays(agent_backend):
    replies = [
        call("read_claim", {}, "1"),
        call("read_policy_wording", {}, "2"),
        call("record_decision", DECISION, "3"),
        call("pay_claim", {"amount": 420.0}, "4"),
        AIMessage(content="The claim is approved and paid."),
    ]
    reply = main.run("CLM-1001", "thread-1", StubModel(messages=iter(replies)))
    assert reply == "The claim is approved and paid."
    claim = agent_backend.get("/api/claims/CLM-1001").json()
    assert claim["status"] == "decided"
    assert claim["payment"]["amount"] == 420.0
    steps = [
        step["message"]
        for step in agent_backend.get("/api/claims/CLM-1001/steps").json()
    ]
    assert steps[0] == "Agent started work on CLM-1001."
    assert steps[-1] == "Paid $420.00."


def test_run_leaves_an_over_limit_claim_for_sign_off(agent_backend):
    over_limit = {**DECISION, "payout": 1150.0}
    replies = [
        call("read_claim", {}, "1"),
        call("record_decision", over_limit, "2"),
        call("pay_claim", {"amount": 1150.0}, "3"),
        AIMessage(content="The claim waits for a handler's sign-off."),
    ]
    main.run("CLM-1002", "thread-2", StubModel(messages=iter(replies)))
    claim = agent_backend.get("/api/claims/CLM-1002").json()
    assert claim["status"] == "waiting_for_sign_off"
    assert claim["payment"] is None
    steps = agent_backend.get("/api/claims/CLM-1002/steps").json()
    assert "blocked" in steps[-1]["message"]


def test_pay_tool_reports_the_block(agent_backend):
    agent_backend.post(
        "/api/claims/CLM-1002/decision", json={**DECISION, "payout": 1150.0}
    )
    pay = next(tool for tool in main.tools_for("CLM-1002") if tool.name == "pay_claim")
    assert "Payment blocked" in pay.invoke({"amount": 1150.0})


def test_instructions_come_from_the_backend(agent_backend):
    assert "UnderCover Agent" in main.instructions()


def test_waiting_claims_are_in_queue_order(agent_backend):
    assert main.waiting_claim_ids() == [f"CLM-{number}" for number in range(1001, 1026)]


def test_result_line(agent_backend):
    assert main.result_line("CLM-1001") == "CLM-1001: no decision"
    agent_backend.post("/api/claims/CLM-1001/decision", json=DECISION)
    assert main.result_line("CLM-1001") == "CLM-1001: approve $420.00 - decided"


def test_cli_works_one_claim(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(cli, "run", lambda claim_id, thread_id: calls.append(claim_id))
    monkeypatch.setattr(cli, "result_line", lambda claim_id: f"{claim_id}: done")
    cli.main(["CLM-1001"])
    assert calls == ["CLM-1001"]
    assert capsys.readouterr().out.strip() == "CLM-1001: done"


def test_cli_works_the_waiting_queue(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(cli, "waiting_claim_ids", lambda: ["CLM-1001", "CLM-1003"])
    monkeypatch.setattr(cli, "run", lambda claim_id, thread_id: calls.append(claim_id))
    monkeypatch.setattr(cli, "result_line", lambda claim_id: f"{claim_id}: done")
    cli.main([])
    assert calls == ["CLM-1001", "CLM-1003"]
    assert capsys.readouterr().out.splitlines() == ["CLM-1001: done", "CLM-1003: done"]


def test_model_name(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    assert main.model().model_name == "openai/gpt-6-luna"
    monkeypatch.setenv("MODEL_NAME", "openrouter/free")
    assert main.model().model_name == "openrouter/free"
