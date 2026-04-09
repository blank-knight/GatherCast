"""Integration tests for Sources CRUD API."""
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import get_db
from app.main import app

TEST_DB_URL = "postgresql+asyncpg://gathercast:gathercast@localhost:5432/gathercast"

# Session-scoped engine so all tests share one event loop and connection pool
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
    """Test client with DB override and per-test table cleanup."""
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


# ── CREATE ────────────────────────────────────────────────

async def test_create_source(client: AsyncClient):
    resp = await client.post("/api/v1/sources", json={
        "name": "Test RSS", "type": "rss",
        "url": "https://example.com/feed.xml",
        "tags": ["tech"], "fetch_interval_minutes": 30,
    })
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["name"] == "Test RSS"
    assert data["type"] == "rss"
    assert data["tags"] == ["tech"]
    assert data["id"] is not None


async def test_create_source_invalid_type(client: AsyncClient):
    resp = await client.post("/api/v1/sources", json={
        "name": "Bad", "type": "instagram", "url": "https://example.com",
    })
    assert resp.status_code == 422


async def test_create_source_interval_too_small(client: AsyncClient):
    resp = await client.post("/api/v1/sources", json={
        "name": "Fast", "type": "rss", "url": "https://example.com",
        "fetch_interval_minutes": 1,
    })
    assert resp.status_code == 422


# ── READ ──────────────────────────────────────────────────

async def test_list_sources_empty(client: AsyncClient):
    resp = await client.get("/api/v1/sources")
    assert resp.status_code == 200
    assert resp.json()["data"] == []


async def test_list_sources(client: AsyncClient):
    await client.post("/api/v1/sources", json={
        "name": "Feed A", "type": "rss", "url": "https://a.com/feed"
    })
    await client.post("/api/v1/sources", json={
        "name": "Feed B", "type": "webpage", "url": "https://b.com"
    })
    resp = await client.get("/api/v1/sources")
    assert resp.status_code == 200
    assert len(resp.json()["data"]) == 2


async def test_get_source_by_id(client: AsyncClient):
    create_resp = await client.post("/api/v1/sources", json={
        "name": "My Feed", "type": "rss", "url": "https://example.com/rss"
    })
    source_id = create_resp.json()["data"]["id"]
    resp = await client.get(f"/api/v1/sources/{source_id}")
    assert resp.status_code == 200
    assert resp.json()["data"]["name"] == "My Feed"


async def test_get_source_not_found(client: AsyncClient):
    resp = await client.get("/api/v1/sources/99999")
    assert resp.status_code == 404


# ── UPDATE ────────────────────────────────────────────────

async def test_update_source(client: AsyncClient):
    create_resp = await client.post("/api/v1/sources", json={
        "name": "Old Name", "type": "rss", "url": "https://example.com/feed"
    })
    source_id = create_resp.json()["data"]["id"]
    resp = await client.patch(f"/api/v1/sources/{source_id}", json={
        "name": "New Name", "is_active": False
    })
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["name"] == "New Name"
    assert data["is_active"] is False


async def test_update_source_not_found(client: AsyncClient):
    resp = await client.patch("/api/v1/sources/99999", json={"name": "x"})
    assert resp.status_code == 404


# ── DELETE ────────────────────────────────────────────────

async def test_delete_source(client: AsyncClient):
    create_resp = await client.post("/api/v1/sources", json={
        "name": "To Delete", "type": "rss", "url": "https://example.com/feed"
    })
    source_id = create_resp.json()["data"]["id"]
    resp = await client.delete(f"/api/v1/sources/{source_id}")
    assert resp.status_code == 200
    assert resp.json()["data"]["deleted"] is True
    get_resp = await client.get(f"/api/v1/sources/{source_id}")
    assert get_resp.status_code == 404


async def test_delete_source_not_found(client: AsyncClient):
    resp = await client.delete("/api/v1/sources/99999")
    assert resp.status_code == 404
