DECISION = {
    "outcome": "approve",
    "payout": 420.0,
    "explanation": "The crew problem canceled the flight and the delay is covered.",
    "policy_section": "Section 3, Trip Delay",
}


def test_add_step(client):
    response = client.post("/api/claims/CLM-1001/steps", json={"message": "Read it."})
    assert response.status_code == 200
    steps = client.get("/api/claims/CLM-1001/steps").json()
    assert steps[0]["message"] == "Read it."


def test_start_claim(client):
    response = client.post("/api/claims/CLM-1001/start")
    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"
    steps = client.get("/api/claims/CLM-1001/steps").json()
    assert steps[-1]["message"] == "Agent started work on CLM-1001."


def test_decide_and_pay_under_limit(client):
    client.post("/api/claims/CLM-1001/start")
    decision = client.post("/api/claims/CLM-1001/decision", json=DECISION)
    assert decision.status_code == 200
    assert decision.json()["status"] == "decided"
    payment = client.post("/api/claims/CLM-1001/payment", json={"amount": 420.0})
    assert payment.status_code == 200
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["decision"]["outcome"] == "approve"
    assert claim["payment"]["amount"] == 420.0
    assert claim["status"] == "decided"


def test_over_limit_payment_is_blocked(client):
    over_limit = {**DECISION, "payout": 1150.0}
    client.post("/api/claims/CLM-1002/start")
    decision = client.post("/api/claims/CLM-1002/decision", json=over_limit)
    assert decision.json()["status"] == "waiting_for_sign_off"
    response = client.post("/api/claims/CLM-1002/payment", json={"amount": 1150.0})
    assert response.status_code == 409
    assert "sign-off" in response.json()["detail"]
    claim = client.get("/api/claims/CLM-1002").json()
    assert claim["status"] == "waiting_for_sign_off"
    assert claim["payment"] is None
    steps = client.get("/api/claims/CLM-1002/steps").json()
    assert "blocked" in steps[-1]["message"]


def test_payment_requires_an_approval(client):
    client.post(
        "/api/claims/CLM-1001/decision",
        json={**DECISION, "outcome": "decline", "payout": 0},
    )
    response = client.post("/api/claims/CLM-1001/payment", json={"amount": 100.0})
    assert response.status_code == 409
    assert "no approval" in response.json()["detail"]


def test_payment_must_match_the_payout(client):
    client.post("/api/claims/CLM-1001/decision", json=DECISION)
    response = client.post("/api/claims/CLM-1001/payment", json={"amount": 500.0})
    assert response.status_code == 409
    assert "does not match" in response.json()["detail"]


def test_payment_happens_once(client):
    client.post("/api/claims/CLM-1001/decision", json=DECISION)
    client.post("/api/claims/CLM-1001/payment", json={"amount": 420.0})
    response = client.post("/api/claims/CLM-1001/payment", json={"amount": 420.0})
    assert response.status_code == 409
    assert "already paid" in response.json()["detail"]


def test_decision_cannot_be_changed(client):
    client.post("/api/claims/CLM-1001/decision", json=DECISION)
    response = client.post("/api/claims/CLM-1001/decision", json=DECISION)
    assert response.status_code == 409
    assert "already decided" in response.json()["detail"]


def test_decline_must_have_zero_payout(client):
    response = client.post(
        "/api/claims/CLM-1001/decision",
        json={**DECISION, "outcome": "decline", "payout": 10.0},
    )
    assert response.status_code == 422


def test_start_a_finished_claim_is_refused(client):
    client.post("/api/claims/CLM-1001/decision", json=DECISION)
    response = client.post("/api/claims/CLM-1001/start")
    assert response.status_code == 409


def test_steps_for_a_missing_claim(client):
    assert client.get("/api/claims/CLM-9999/steps").status_code == 404
