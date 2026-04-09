"""Tests for publish service and endpoint."""
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import get_db
from app.main import app
from app.models.platform import Platform
from app.models.post import Post
from app.publishers.base_publisher import PublishResult

TEST_DB_URL = "postgresql+asyncpg://gathercast:gathercast@localhost:5432/gathercast"


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="session")
async def db_engine():
    engine = create_async_engine(TEST_DB_URL, echo=False)
    yield engine
    await engine.dispose()


@pytest.fixture(scope="session")
async def session_factory(db_engine):
    return async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture
async def client(session_factory):
    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    async with session_factory() as session:
        await session.execute(text("DELETE FROM publish_logs"))
        await session.execute(text("DELETE FROM platforms"))
        await session.execute(text("DELETE FROM posts"))
        await session.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# ── Unit: publishers ──────────────────────────────────────

async def test_webhook_publisher_success():
    from app.publishers.webhook_publisher import WebhookPublisher

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.content = b'{"url": "https://hooks.example.com/123"}'
    mock_resp.json.return_value = {"url": "https://hooks.example.com/123"}
    mock_resp.raise_for_status = MagicMock()

    with patch("app.publishers.webhook_publisher.httpx.AsyncClient") as mock_cls:
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_cls.return_value = mock_client

        result = await WebhookPublisher().publish(
            "Title", "Content",
            {"url": "https://hooks.example.com", "token": "abc"}
        )

    assert result.ok is True


async def test_webhook_publisher_no_url():
    from app.publishers.webhook_publisher import WebhookPublisher
    result = await WebhookPublisher().publish("Title", "Content", {})
    assert result.ok is False
    assert "No URL" in result.error_msg


async def test_custom_publisher_template():
    from app.publishers.custom_publisher import CustomPublisher

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.content = b""
    mock_resp.raise_for_status = MagicMock()

    with patch("app.publishers.custom_publisher.httpx.AsyncClient") as mock_cls:
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_cls.return_value = mock_client

        result = await CustomPublisher().publish(
            "My Title", "My Content",
            {
                "url": "https://custom.example.com",
                "body_template": '{"heading": "{{title}}", "body": "{{content}}"}',
            }
        )

        call_args = mock_client.post.call_args
        sent_body = call_args.kwargs.get("json") or call_args[1].get("json")
        assert sent_body["heading"] == "My Title"
        assert sent_body["body"] == "My Content"

    assert result.ok is True


# ── Integration: publish endpoint ────────────────────────

async def test_publish_post_to_webhook(client: AsyncClient, session_factory):
    """Full publish flow: create post + platform, publish, verify log."""
    # Create post
    post_resp = await client.post("/api/v1/posts", json={
        "title": "Webhook Test Post",
        "content_md": "Hello from test",
    })
    post_id = post_resp.json()["data"]["id"]

    # Create webhook platform
    plat_resp = await client.post("/api/v1/platforms", json={
        "name": "Test Webhook",
        "type": "webhook",
        "credentials": {"url": "https://hooks.test.example.com"},
    })
    platform_id = plat_resp.json()["data"]["id"]

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.content = b""
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = {}

    with patch("app.publishers.webhook_publisher.httpx.AsyncClient") as mock_cls:
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_cls.return_value = mock_client

        resp = await client.post("/api/v1/publish", json={
            "post_id": post_id,
            "platform_ids": [platform_id],
        })

    assert resp.status_code == 200
    results = resp.json()["data"]
    assert len(results) == 1
    assert results[0]["status"] == "success"
    assert results[0]["platform_id"] == platform_id


async def test_publish_post_not_found(client: AsyncClient):
    resp = await client.post("/api/v1/publish", json={
        "post_id": 99999,
        "platform_ids": [1],
    })
    assert resp.status_code == 404


async def test_publish_records_failure(client: AsyncClient, session_factory):
    """When webhook fails, publish_log records status=failed."""
    post_resp = await client.post("/api/v1/posts", json={"title": "Fail Test"})
    post_id = post_resp.json()["data"]["id"]

    plat_resp = await client.post("/api/v1/platforms", json={
        "name": "Fail Webhook",
        "type": "webhook",
        "credentials": {"url": "https://fail.example.com"},
    })
    platform_id = plat_resp.json()["data"]["id"]

    with patch("app.publishers.webhook_publisher.httpx.AsyncClient") as mock_cls:
        import httpx
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(side_effect=httpx.ConnectError("refused"))
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_cls.return_value = mock_client

        resp = await client.post("/api/v1/publish", json={
            "post_id": post_id,
            "platform_ids": [platform_id],
        })

    assert resp.status_code == 200
    results = resp.json()["data"]
    assert results[0]["status"] == "failed"
    assert results[0]["error_msg"]
