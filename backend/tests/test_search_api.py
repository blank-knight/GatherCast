"""Tests for full-text search API (pg_trgm ILIKE)."""
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import get_db
from app.main import app
from app.models.item import Item
from app.models.source import Source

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
        await session.execute(text("DELETE FROM items"))
        await session.execute(text("DELETE FROM sources"))
        await session.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


async def _seed_search_items(session_factory):
    """Create items with Chinese and English content for search tests."""
    async with session_factory() as session:
        source = Source(name="Search Test", type="rss", url="https://search.test/rss")
        session.add(source)
        await session.commit()
        await session.refresh(source)

        items_data = [
            {
                "title": "人工智能的最新进展",
                "content": "深度学习和机器学习正在改变科技行业。",
                "ai_summary": "本文介绍了人工智能领域的重要突破。",
                "url_hash": "srch_hash_001",
            },
            {
                "title": "Python Programming Tips",
                "content": "Advanced async programming with asyncio library.",
                "ai_summary": "Python异步编程最佳实践指南。",
                "url_hash": "srch_hash_002",
            },
            {
                "title": "Climate Change News",
                "content": "Global temperatures continue to rise.",
                "ai_summary": None,
                "url_hash": "srch_hash_003",
            },
        ]

        for i, d in enumerate(items_data):
            item = Item(
                source_id=source.id,
                title=d["title"],
                content=d["content"],
                url=f"https://search.test/item-{i + 1}",
                url_hash=d["url_hash"],
                ai_summary=d.get("ai_summary"),
            )
            session.add(item)
        await session.commit()


# ── Search tests ──────────────────────────────────────────

async def test_search_requires_query(client: AsyncClient):
    """q is required; missing it returns 422."""
    resp = await client.get("/api/v1/search")
    assert resp.status_code == 422


async def test_search_empty_results(client: AsyncClient):
    resp = await client.get("/api/v1/search?q=nonexistentterm12345")
    assert resp.status_code == 200
    body = resp.json()
    assert body["data"] == []
    assert body["meta"]["total"] == 0


async def test_search_by_title(client: AsyncClient, session_factory):
    await _seed_search_items(session_factory)
    resp = await client.get("/api/v1/search?q=Python")
    assert resp.status_code == 200
    body = resp.json()
    assert body["meta"]["total"] == 1
    assert "Python" in body["data"][0]["title"]


async def test_search_by_content(client: AsyncClient, session_factory):
    await _seed_search_items(session_factory)
    resp = await client.get("/api/v1/search?q=asyncio")
    assert resp.status_code == 200
    assert resp.json()["meta"]["total"] == 1


async def test_search_chinese_keyword(client: AsyncClient, session_factory):
    await _seed_search_items(session_factory)
    resp = await client.get("/api/v1/search?q=人工智能")
    assert resp.status_code == 200
    body = resp.json()
    assert body["meta"]["total"] >= 1
    # The AI article should be in results
    titles = [item["title"] for item in body["data"]]
    assert any("人工智能" in t for t in titles)


async def test_search_by_ai_summary(client: AsyncClient, session_factory):
    await _seed_search_items(session_factory)
    resp = await client.get("/api/v1/search?q=最佳实践")
    assert resp.status_code == 200
    assert resp.json()["meta"]["total"] == 1


async def test_search_pagination(client: AsyncClient, session_factory):
    await _seed_search_items(session_factory)
    # "a" matches English content
    resp = await client.get("/api/v1/search?q=a&page=1&size=2")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["data"]) <= 2
    assert body["meta"]["page"] == 1
    assert body["meta"]["size"] == 2


async def test_search_returns_meta_with_query(client: AsyncClient, session_factory):
    await _seed_search_items(session_factory)
    resp = await client.get("/api/v1/search?q=Python")
    body = resp.json()
    assert body["meta"]["query"] == "Python"
