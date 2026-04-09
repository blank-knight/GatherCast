"""Tests for Feed Query API."""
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


async def _seed_items(session_factory, count: int = 3) -> tuple[int, list[int]]:
    """Create a source and `count` items, return (source_id, [item_ids])."""
    async with session_factory() as session:
        source = Source(name="Feed Test", type="rss", url="https://feed.test/rss")
        session.add(source)
        await session.commit()
        await session.refresh(source)

        items = []
        for i in range(count):
            item = Item(
                source_id=source.id,
                title=f"Article {i + 1}",
                content=f"Content {i + 1}",
                url=f"https://feed.test/article-{i + 1}",
                url_hash=f"feedhash{i:04d}",
                ai_summary=f"Summary {i + 1}" if i < 2 else None,
                ai_tags=["tech"] if i == 0 else [],
            )
            session.add(item)
        await session.commit()

        result = await session.execute(
            text("SELECT id FROM items WHERE source_id = :sid ORDER BY id"),
            {"sid": source.id},
        )
        item_ids = [r[0] for r in result.fetchall()]
        return source.id, item_ids


# ── List feed ─────────────────────────────────────────────

async def test_list_feed_empty(client: AsyncClient):
    resp = await client.get("/api/v1/feed")
    assert resp.status_code == 200
    body = resp.json()
    assert body["data"] == []
    assert body["meta"]["total"] == 0


async def test_list_feed_returns_items(client: AsyncClient, session_factory):
    await _seed_items(session_factory, 3)
    resp = await client.get("/api/v1/feed")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["data"]) == 3
    assert body["meta"]["total"] == 3


async def test_list_feed_pagination(client: AsyncClient, session_factory):
    await _seed_items(session_factory, 3)
    resp = await client.get("/api/v1/feed?page=1&size=2")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["data"]) == 2
    assert body["meta"]["total"] == 3
    assert body["meta"]["page"] == 1

    resp2 = await client.get("/api/v1/feed?page=2&size=2")
    assert len(resp2.json()["data"]) == 1


async def test_list_feed_filter_by_source(client: AsyncClient, session_factory):
    source_id, _ = await _seed_items(session_factory, 2)
    resp = await client.get(f"/api/v1/feed?source_ids={source_id}")
    assert resp.status_code == 200
    assert resp.json()["meta"]["total"] == 2


async def test_list_feed_filter_is_read(client: AsyncClient, session_factory):
    _, item_ids = await _seed_items(session_factory, 3)
    # Mark first item as read
    await client.post(f"/api/v1/feed/{item_ids[0]}/read")
    resp = await client.get("/api/v1/feed?is_read=true")
    assert resp.status_code == 200
    assert resp.json()["meta"]["total"] == 1


# ── Get item detail ───────────────────────────────────────

async def test_get_item_detail(client: AsyncClient, session_factory):
    _, item_ids = await _seed_items(session_factory, 1)
    resp = await client.get(f"/api/v1/feed/{item_ids[0]}")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["id"] == item_ids[0]
    assert data["title"] == "Article 1"


async def test_get_item_not_found(client: AsyncClient):
    resp = await client.get("/api/v1/feed/999999")
    assert resp.status_code == 404


# ── Mark read / unread ────────────────────────────────────

async def test_mark_read(client: AsyncClient, session_factory):
    _, item_ids = await _seed_items(session_factory, 1)
    resp = await client.post(f"/api/v1/feed/{item_ids[0]}/read")
    assert resp.status_code == 200
    assert resp.json()["data"]["is_read"] is True


async def test_mark_unread(client: AsyncClient, session_factory):
    _, item_ids = await _seed_items(session_factory, 1)
    await client.post(f"/api/v1/feed/{item_ids[0]}/read")
    resp = await client.post(f"/api/v1/feed/{item_ids[0]}/unread")
    assert resp.status_code == 200
    assert resp.json()["data"]["is_read"] is False


async def test_mark_read_not_found(client: AsyncClient):
    resp = await client.post("/api/v1/feed/999999/read")
    assert resp.status_code == 404


# ── Star / unstar ─────────────────────────────────────────

async def test_mark_starred(client: AsyncClient, session_factory):
    _, item_ids = await _seed_items(session_factory, 1)
    resp = await client.post(f"/api/v1/feed/{item_ids[0]}/star")
    assert resp.status_code == 200
    assert resp.json()["data"]["is_starred"] is True


async def test_mark_unstarred(client: AsyncClient, session_factory):
    _, item_ids = await _seed_items(session_factory, 1)
    await client.post(f"/api/v1/feed/{item_ids[0]}/star")
    resp = await client.post(f"/api/v1/feed/{item_ids[0]}/unstar")
    assert resp.status_code == 200
    assert resp.json()["data"]["is_starred"] is False
