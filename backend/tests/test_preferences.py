"""Tests for user preferences API and relevance scoring."""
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
        await session.execute(text("DELETE FROM user_preferences"))
        await session.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


async def test_get_preferences_creates_default(client: AsyncClient):
    resp = await client.get("/api/v1/preferences")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["interest_keywords"] == []
    assert data["interest_topics"] == []
    assert data["summary_language"] == "zh"


async def test_update_keywords(client: AsyncClient):
    resp = await client.patch("/api/v1/preferences", json={
        "interest_keywords": ["AI", "机器学习", "Python"],
        "summary_language": "zh",
    })
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "AI" in data["interest_keywords"]
    assert data["summary_language"] == "zh"


async def test_partial_update_preserves_fields(client: AsyncClient):
    await client.patch("/api/v1/preferences", json={
        "interest_keywords": ["AI"],
        "interest_topics": ["tech", "finance"],
    })
    resp = await client.patch("/api/v1/preferences", json={
        "summary_language": "en"
    })
    data = resp.json()["data"]
    # keywords should be preserved
    assert "AI" in data["interest_keywords"]
    assert data["summary_language"] == "en"


# ── Unit: relevance scoring ────────────────────────────────

def test_relevance_score_all_match():
    from app.services.ai_service import _compute_relevance
    score = _compute_relevance("AI and machine learning article", ["AI", "machine learning"])
    assert score == 1.0


def test_relevance_score_partial_match():
    from app.services.ai_service import _compute_relevance
    score = _compute_relevance("AI article about technology", ["AI", "machine learning"])
    assert score == 0.5


def test_relevance_score_no_match():
    from app.services.ai_service import _compute_relevance
    score = _compute_relevance("Sports news today", ["AI", "machine learning"])
    assert score == 0.0


def test_relevance_score_empty_keywords():
    from app.services.ai_service import _compute_relevance
    score = _compute_relevance("Any text here", [])
    assert score == 0.0
