"""API contract tests, in mock mode (no key, no provider calls)."""

import os

import pytest
from fastapi.testclient import TestClient

os.environ["ENGINE_MOCK"] = "1"
from engine.api import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # runs lifespan: index + mock model built once
        yield c


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "model": "mock"}


def test_lead_only_message_makes_no_call(client):
    body = client.post("/reply", json={"message": "mero naam Bikash Karki ho, number 9812345678"}).json()
    assert body["provider_calls"] == 0
    assert body["lead_fields"] == {"name": "Bikash Karki", "phone": "9812345678", "preferred_branch": None}
    assert "retrieved_context" not in body  # KB text stays internal


def test_question_makes_one_call(client):
    body = client.post("/reply", json={"message": "Is there car parking at the Thamel branch?"}).json()
    assert body["provider_calls"] == 1
    assert body["lead_fields"]["preferred_branch"] == "Thamel"


def test_history_echo_is_not_a_lead(client):
    history = [{"role": "bot", "text": "WhatsApp us on 9801122334"}]
    body = client.post("/reply", json={"message": "ok, 9801122334 ma message garchu", "history": history}).json()
    assert body["lead_fields"]["phone"] is None


@pytest.mark.parametrize("payload", [{"message": ""}, {}, {"message": "hi", "history": [{"role": "admin", "text": "x"}]}])
def test_invalid_requests_rejected(client, payload):
    assert client.post("/reply", json=payload).status_code == 422
