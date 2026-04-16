"""Tests for AI Writing Assistant router."""
from unittest.mock import AsyncMock, patch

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
    with patch("app.routers.ai.is_ai_configured", return_value=False):
        resp = await client.post("/api/v1/ai/assist", json={
            "text": "Hello", "action": "polish"
        })
    assert resp.status_code == 503


async def test_assist_polish(client: AsyncClient):
    with patch("app.routers.ai.is_ai_configured", return_value=True), \
         patch("app.routers.ai.get_assist_model", return_value="claude-sonnet-4-6"), \
         patch("app.routers.ai.llm_complete",
               new_callable=AsyncMock,
               return_value="润色后的文字"):
        resp = await client.post("/api/v1/ai/assist", json={
            "text": "原始文字", "action": "polish"
        })

    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["result"] == "润色后的文字"
    assert data["action"] == "polish"


async def test_assist_all_actions(client: AsyncClient):
    """All four actions are accepted."""
    with patch("app.routers.ai.is_ai_configured", return_value=True), \
         patch("app.routers.ai.get_assist_model", return_value="claude-sonnet-4-6"), \
         patch("app.routers.ai.llm_complete",
               new_callable=AsyncMock,
               return_value="result"):
        for action in ("polish", "expand", "shorten", "rewrite"):
            resp = await client.post("/api/v1/ai/assist", json={
                "text": "test text", "action": action
            })
            assert resp.status_code == 200, f"action={action} failed"
