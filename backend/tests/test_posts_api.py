"""Tests for Posts (drafts) CRUD API."""
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import get_db
from app.main import app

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
        await session.execute(text("DELETE FROM posts"))
        await session.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


async def test_create_post(client: AsyncClient):
    resp = await client.post("/api/v1/posts", json={
        "title": "My Draft", "content_md": "# Hello\nWorld"
    })
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["title"] == "My Draft"
    assert data["content_md"] == "# Hello\nWorld"
    assert data["status"] == "draft"
    assert data["id"] is not None


async def test_create_post_defaults(client: AsyncClient):
    resp = await client.post("/api/v1/posts", json={})
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["status"] == "draft"


async def test_list_posts_empty(client: AsyncClient):
    resp = await client.get("/api/v1/posts")
    assert resp.status_code == 200
    assert resp.json()["data"] == []


async def test_list_posts(client: AsyncClient):
    await client.post("/api/v1/posts", json={"title": "Post A"})
    await client.post("/api/v1/posts", json={"title": "Post B"})
    resp = await client.get("/api/v1/posts")
    assert resp.status_code == 200
    assert len(resp.json()["data"]) == 2


async def test_get_post_by_id(client: AsyncClient):
    create_resp = await client.post("/api/v1/posts", json={"title": "Specific Post"})
    post_id = create_resp.json()["data"]["id"]
    resp = await client.get(f"/api/v1/posts/{post_id}")
    assert resp.status_code == 200
    assert resp.json()["data"]["title"] == "Specific Post"


async def test_get_post_not_found(client: AsyncClient):
    resp = await client.get("/api/v1/posts/99999")
    assert resp.status_code == 404


async def test_update_post(client: AsyncClient):
    create_resp = await client.post("/api/v1/posts", json={"title": "Old Title"})
    post_id = create_resp.json()["data"]["id"]
    resp = await client.patch(f"/api/v1/posts/{post_id}", json={
        "title": "New Title", "content_md": "Updated content"
    })
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["title"] == "New Title"
    assert data["content_md"] == "Updated content"


async def test_update_post_status(client: AsyncClient):
    create_resp = await client.post("/api/v1/posts", json={"title": "Draft"})
    post_id = create_resp.json()["data"]["id"]
    resp = await client.patch(f"/api/v1/posts/{post_id}", json={"status": "published"})
    assert resp.status_code == 200
    assert resp.json()["data"]["status"] == "published"


async def test_delete_post(client: AsyncClient):
    create_resp = await client.post("/api/v1/posts", json={"title": "To Delete"})
    post_id = create_resp.json()["data"]["id"]
    resp = await client.delete(f"/api/v1/posts/{post_id}")
    assert resp.status_code == 200
    assert resp.json()["data"]["deleted"] is True
    get_resp = await client.get(f"/api/v1/posts/{post_id}")
    assert get_resp.status_code == 404


async def test_delete_post_not_found(client: AsyncClient):
    resp = await client.delete("/api/v1/posts/99999")
    assert resp.status_code == 404
