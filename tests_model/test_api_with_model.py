"""One test of the API with the real model, including its start-up."""

from fastapi.testclient import TestClient

from api import app


def test_otp_fraud_with_the_real_model(monkeypatch):
    for name in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    request = {
        "problem": "FRAUD",
        "bank_type": "COMMERCIAL",
        "paid_on": "2027-01-01",
        "question": "I told a caller my OTP and lost money",
    }
    with TestClient(app) as client:
        response = client.post("/api/answer", json=request)
    assert response.status_code == 200
    assert response.json()["rules"][0]["id"] == "fraud-customer-negligence-2027"
