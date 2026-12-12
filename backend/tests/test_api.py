from fastapi.routing import APIRoute

from backend import seed
from backend.main import app


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_claims(client):
    claims = client.get("/api/claims").json()
    assert len(claims) == 25
    assert claims[0]["claim_id"] == "CLM-1001"
    assert claims[0]["status"] == "waiting"
    assert claims[0]["customer_name"] == "Maya Patel"
    assert claims[0]["outcome"] is None


def test_get_claim(client):
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["status"] == "waiting"
    assert claim["amount_claimed"] == 420.0
    assert len(claim["items"]) == 3
    assert len(claim["documents"]) == 4
    assert claim["policy"]["plan"] == "premium"
    assert claim["policy"]["trip"]["destination"] == "Rome, Italy"
    assert claim["customer"]["name"] == "Maya Patel"
    assert claim["decision"] is None
    assert claim["payment"] is None


def test_missing_claim(client):
    assert client.get("/api/claims/CLM-9999").status_code == 404


def test_policy_wording(client):
    wording = client.get("/api/policy-wording").json()["wording"]
    assert "Trip Delay" in wording
    assert "deductible" in wording


def test_agent_instructions(client):
    instructions = client.get("/api/agent/instructions").json()["instructions"]
    assert "UnderCover Agent" in instructions
    assert "evals" not in instructions


def test_operations_have_operation_id_and_docstring():
    routes = [
        route
        for route in app.routes
        if isinstance(route, APIRoute) and route.path.startswith("/api/")
    ]
    assert routes
    for route in routes:
        assert route.operation_id
        docstring = route.endpoint.__doc__
        assert docstring
        assert "\n" not in docstring.strip()


def test_seed_resets(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("UNDERCOVER_DB", str(tmp_path / "seed.db"))
    seed.main()
    assert "Seeded 25 claims, 50 policies, 49 customers." in capsys.readouterr().out
