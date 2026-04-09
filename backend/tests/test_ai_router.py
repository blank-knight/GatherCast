"""Tests for AI Writing Assistant router."""
from unittest.mock import MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac


async def test_assist_invalid_action(client: AsyncClient):
    resp = await client.post("/api/v1/ai/assist", json={
        "text": "Hello world", "action": "dance"
    })
    assert resp.status_code == 422


async def test_assist_empty_text(client: AsyncClient):
    resp = await client.post("/api/v1/ai/assist", json={
        "text": "   ", "action": "polish"
    })
    assert resp.status_code == 422


async def test_assist_no_api_key(client: AsyncClient):
    with patch("app.routers.ai.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        resp = await client.post("/api/v1/ai/assist", json={
            "text": "Hello", "action": "polish"
        })
    assert resp.status_code == 503


async def test_assist_polish(client: AsyncClient):
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text="润色后的文字")]

    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_message

    with patch("app.routers.ai.settings") as mock_settings, \
         patch("app.routers.ai.anthropic.Anthropic", return_value=mock_client):
        mock_settings.anthropic_api_key = "test-key"
        resp = await client.post("/api/v1/ai/assist", json={
            "text": "原始文字", "action": "polish"
        })

    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["result"] == "润色后的文字"
    assert data["action"] == "polish"


async def test_assist_all_actions(client: AsyncClient):
    """All four actions are accepted."""
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text="result")]
    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_message

    with patch("app.routers.ai.settings") as mock_settings, \
         patch("app.routers.ai.anthropic.Anthropic", return_value=mock_client):
        mock_settings.anthropic_api_key = "test-key"
        for action in ("polish", "expand", "shorten", "rewrite"):
            resp = await client.post("/api/v1/ai/assist", json={
                "text": "test text", "action": action
            })
            assert resp.status_code == 200, f"action={action} failed"
