"""API tests that run without the lifespan, so no MCP server or model starts."""
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from src.hitl.api import app, message_text


class FakeGraph:
    async def aget_state(self, config):
        return SimpleNamespace(interrupts=())

    async def ainvoke(self, *args, **kwargs):
        raise RuntimeError("secret internal detail")


@pytest.fixture
def client():
    app.state.graph = FakeGraph()
    return TestClient(app)


def test_approval_without_pending_request_is_rejected(client):
    response = client.post("/api/approve", json={"thread_id": "x", "decision": "approve"})
    assert response.status_code == 409


def test_internal_errors_are_not_exposed(client):
    response = client.post("/api/chat", json={"message": "hi"})
    assert response.status_code == 500
    assert "secret" not in response.text


def test_invalid_ticker_is_rejected(client):
    assert client.get("/api/company/AAPL%20DROP").status_code == 400


def test_message_text_flattens_content_blocks():
    assert message_text([{"type": "text", "text": "Hello "}, "world"]) == "Hello world"
