"""Tests for Platforms CRUD API with Fernet credential encryption."""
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
        await session.execute(text("DELETE FROM platforms"))
        await session.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


async def test_create_platform_webhook(client: AsyncClient):
    resp = await client.post("/api/v1/platforms", json={
        "name": "My Webhook",
        "type": "webhook",
        "credentials": {"url": "https://hooks.example.com/test", "token": "abc123"},
    })
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["name"] == "My Webhook"
    assert data["type"] == "webhook"
    # Credentials are NOT returned in response (encrypted on server)
    assert "credentials" not in data
    assert "encrypted_credentials" not in data


async def test_create_platform_invalid_type(client: AsyncClient):
    resp = await client.post("/api/v1/platforms", json={
        "name": "Bad", "type": "instagram"
    })
    assert resp.status_code == 422


async def test_list_platforms_empty(client: AsyncClient):
    resp = await client.get("/api/v1/platforms")
    assert resp.status_code == 200
    assert resp.json()["data"] == []


async def test_list_platforms(client: AsyncClient):
    await client.post("/api/v1/platforms", json={"name": "A", "type": "webhook"})
    await client.post("/api/v1/platforms", json={"name": "B", "type": "custom"})
    resp = await client.get("/api/v1/platforms")
    assert len(resp.json()["data"]) == 2


async def test_credentials_encrypted_in_db(client: AsyncClient, session_factory):
    """Verify credentials are stored encrypted, not plaintext."""
    await client.post("/api/v1/platforms", json={
        "name": "Encrypted Test",
        "type": "webhook",
        "credentials": {"url": "https://secret.example.com", "token": "supersecret"},
    })
    async with session_factory() as session:
        result = await session.execute(
            text("SELECT encrypted_credentials FROM platforms WHERE name = 'Encrypted Test'")
        )
        encrypted = result.scalar_one()

    # Must not contain plaintext secret
    assert "supersecret" not in encrypted
    assert "https://secret.example.com" not in encrypted


async def test_credentials_round_trip(client: AsyncClient, session_factory):
    """Decrypted credentials match what was stored."""
    from app.core.database import AsyncSessionLocal
    from app.services.platform_service import get_credentials

    resp = await client.post("/api/v1/platforms", json={
        "name": "Round Trip",
        "type": "webhook",
        "credentials": {"url": "https://rt.example.com", "token": "rt_token"},
    })
    platform_id = resp.json()["data"]["id"]

    async with AsyncSessionLocal() as db:
        creds = await get_credentials(db, platform_id)

    assert creds["url"] == "https://rt.example.com"
    assert creds["token"] == "rt_token"


async def test_update_platform(client: AsyncClient):
    resp = await client.post("/api/v1/platforms", json={
        "name": "Old Name", "type": "custom"
    })
    pid = resp.json()["data"]["id"]
    resp = await client.patch(f"/api/v1/platforms/{pid}", json={"name": "New Name", "is_active": False})
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["name"] == "New Name"
    assert data["is_active"] is False


async def test_delete_platform(client: AsyncClient):
    resp = await client.post("/api/v1/platforms", json={"name": "To Delete", "type": "custom"})
    pid = resp.json()["data"]["id"]
    resp = await client.delete(f"/api/v1/platforms/{pid}")
    assert resp.status_code == 200
    assert resp.json()["data"]["deleted"] is True
    get_resp = await client.get(f"/api/v1/platforms/{pid}")
    assert get_resp.status_code == 404
