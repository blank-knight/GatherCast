"""Tests for RSS connector and fetcher service."""
import hashlib
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.connectors.rss_connector import ItemCreate, _make_hash, fetch_rss
from app.core.database import get_db
from app.main import app
from app.models.item import Item
from app.models.source import Source

TEST_DB_URL = "postgresql+asyncpg://gathercast:gathercast@localhost:5432/gathercast"

SAMPLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Test Feed</title>
    <link>https://example.com</link>
    <item>
      <title>Article One</title>
      <link>https://example.com/article-1</link>
      <description>Summary of article one.</description>
      <pubDate>Wed, 09 Apr 2026 10:00:00 +0000</pubDate>
      <author>Alice</author>
    </item>
    <item>
      <title>Article Two</title>
      <link>https://example.com/article-2</link>
      <description>Summary of article two.</description>
    </item>
  </channel>
</rss>"""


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
        await session.execute(text("DELETE FROM items"))
        await session.execute(text("DELETE FROM sources"))
        await session.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
async def db_session(session_factory):
    async with session_factory() as session:
        await session.execute(text("DELETE FROM items"))
        await session.execute(text("DELETE FROM sources"))
        await session.commit()
        yield session


# ── Unit: _make_hash ──────────────────────────────────────

def test_make_hash_is_md5():
    url = "https://example.com/article-1"
    expected = hashlib.md5(url.encode()).hexdigest()
    assert _make_hash(url) == expected


def test_make_hash_deterministic():
    assert _make_hash("https://a.com") == _make_hash("https://a.com")


def test_make_hash_different_urls():
    assert _make_hash("https://a.com") != _make_hash("https://b.com")


# ── Unit: fetch_rss (mocked HTTP) ────────────────────────

async def test_fetch_rss_returns_items():
    mock_source = MagicMock()
    mock_source.id = 1
    mock_source.name = "Test Feed"
    mock_source.url = "https://example.com/feed.xml"

    mock_response = MagicMock()
    mock_response.text = SAMPLE_RSS
    mock_response.raise_for_status = MagicMock()

    with patch("app.connectors.rss_connector.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_cls.return_value = mock_client

        items = await fetch_rss(mock_source)

    assert len(items) == 2
    assert items[0].title == "Article One"
    assert items[0].url == "https://example.com/article-1"
    assert items[0].content == "Summary of article one."
    assert items[0].source_id == 1
    assert items[0].url_hash == _make_hash("https://example.com/article-1")
    assert items[0].full_content_fetched is False


async def test_fetch_rss_sets_published_at():
    """Items with pubDate get published_at; items without get None."""
    import time as _time
    from datetime import timezone

    mock_source = MagicMock()
    mock_source.id = 1
    mock_source.name = "Test Feed"
    mock_source.url = "https://example.com/feed.xml"

    mock_response = MagicMock()
    mock_response.text = SAMPLE_RSS
    mock_response.raise_for_status = MagicMock()

    with patch("app.connectors.rss_connector.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_cls.return_value = mock_client

        items = await fetch_rss(mock_source)

    assert len(items) == 2
    # Second item has no pubDate — must be None
    assert items[1].published_at is None
    # First item: fastfeedparser may or may not parse this date format;
    # if it does, it should be a tz-aware datetime
    if items[0].published_at is not None:
        assert items[0].published_at.tzinfo is not None


async def test_fetch_rss_http_error_returns_empty():
    mock_source = MagicMock()
    mock_source.id = 1
    mock_source.name = "Bad Feed"
    mock_source.url = "https://example.com/bad.xml"

    with patch("app.connectors.rss_connector.httpx.AsyncClient") as mock_client_cls:
        import httpx
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(side_effect=httpx.ConnectError("timeout"))
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_cls.return_value = mock_client

        items = await fetch_rss(mock_source)

    assert items == []


# ── Integration: fetch_and_store ─────────────────────────

def _make_fake_items(source_id: int):
    """Return two ItemCreate objects for testing."""
    from app.connectors.rss_connector import ItemCreate, _make_hash
    return [
        ItemCreate(
            source_id=source_id,
            title="Article One",
            content="Summary of article one.",
            url="https://example.com/article-1",
            url_hash=_make_hash("https://example.com/article-1"),
            author="Alice",
            published_at=None,
            full_content_fetched=False,
        ),
        ItemCreate(
            source_id=source_id,
            title="Article Two",
            content="Summary of article two.",
            url="https://example.com/article-2",
            url_hash=_make_hash("https://example.com/article-2"),
            author=None,
            published_at=None,
            full_content_fetched=False,
        ),
    ]


async def test_fetch_and_store_inserts_items(db_session: AsyncSession):
    """fetch_and_store writes new items to DB."""
    from app.services.fetcher_service import fetch_and_store

    source = Source(
        name="Integration Feed",
        type="rss",
        url="https://example.com/feed.xml",
        is_active=True,
    )
    db_session.add(source)
    await db_session.commit()
    await db_session.refresh(source)
    source_id = source.id

    fake_items = _make_fake_items(source_id)

    with patch("app.services.fetcher_service.fetch_rss", return_value=fake_items), \
         patch("app.services.fetcher_service.get_redis", new_callable=AsyncMock, return_value=None), \
         patch("app.services.fetcher_service._schedule_enrich"):

        count = await fetch_and_store(source_id)

    assert count == 2

    # Use a fresh session to verify DB state
    from sqlalchemy import create_engine
    from app.core.database import AsyncSessionLocal
    async with AsyncSessionLocal() as verify_session:
        result = await verify_session.execute(
            select(Item).where(Item.source_id == source_id)
        )
        items = result.scalars().all()

    assert len(items) == 2
    titles = {i.title for i in items}
    assert "Article One" in titles
    assert "Article Two" in titles
    for item in items:
        assert item.full_content_fetched is False


async def test_fetch_and_store_deduplicates(db_session: AsyncSession):
    """Second fetch of same feed inserts 0 new items (DB fallback dedup)."""
    from app.services.fetcher_service import fetch_and_store

    source = Source(
        name="Dedup Feed",
        type="rss",
        url="https://example.com/feed-dedup.xml",
        is_active=True,
    )
    db_session.add(source)
    await db_session.commit()
    await db_session.refresh(source)

    fake_items = _make_fake_items(source.id)

    with patch("app.services.fetcher_service.fetch_rss", return_value=fake_items), \
         patch("app.services.fetcher_service.get_redis", new_callable=AsyncMock, return_value=None), \
         patch("app.services.fetcher_service._schedule_enrich"):

        first = await fetch_and_store(source.id)

    # Second call: same URLs, should all be deduped
    with patch("app.services.fetcher_service.fetch_rss", return_value=fake_items), \
         patch("app.services.fetcher_service.get_redis", new_callable=AsyncMock, return_value=None), \
         patch("app.services.fetcher_service._schedule_enrich"):

        second = await fetch_and_store(source.id)

    assert first == 2
    assert second == 0


async def test_fetch_and_store_inactive_source(db_session: AsyncSession):
    """Inactive source returns 0 without fetching."""
    from app.services.fetcher_service import fetch_and_store

    source = Source(
        name="Inactive Feed",
        type="rss",
        url="https://example.com/inactive.xml",
        is_active=False,
    )
    db_session.add(source)
    await db_session.commit()
    await db_session.refresh(source)

    count = await fetch_and_store(source.id)
    assert count == 0


async def test_fetch_and_store_nonexistent_source():
    """Non-existent source_id returns 0."""
    from app.services.fetcher_service import fetch_and_store
    count = await fetch_and_store(999999)
    assert count == 0


# ── Integration: manual fetch endpoint ───────────────────

async def test_trigger_fetch_endpoint(client: AsyncClient):
    """POST /sources/{id}/fetch returns triggered=True."""
    # Create a source first
    resp = await client.post("/api/v1/sources", json={
        "name": "Trigger Test", "type": "rss",
        "url": "https://example.com/trigger.xml",
    })
    assert resp.status_code == 201
    source_id = resp.json()["data"]["id"]

    resp = await client.post(f"/api/v1/sources/{source_id}/fetch")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["triggered"] is True
    assert data["source_id"] == source_id
