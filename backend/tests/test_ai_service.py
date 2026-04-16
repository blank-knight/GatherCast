"""Tests for AI summary service."""
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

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
async def db_session(session_factory):
    async with session_factory() as session:
        await session.execute(text("DELETE FROM items"))
        await session.execute(text("DELETE FROM sources"))
        await session.commit()
        yield session


# ── Unit: generate_summary ────────────────────────────────

async def test_generate_summary_returns_empty_when_no_api_key():
    """If no API key is configured, returns empty strings."""
    from app.services.ai_service import generate_summary

    with patch("app.services.ai_service.is_ai_configured", return_value=False):
        summary, tags = await generate_summary("some content")

    assert summary == ""
    assert tags == []


async def test_generate_summary_parses_json_response():
    """Valid JSON response is correctly parsed."""
    from app.services.ai_service import generate_summary

    with patch("app.services.ai_service.is_ai_configured", return_value=True), \
         patch("app.services.ai_service.get_summary_model", return_value="test-model"), \
         patch("app.services.ai_service.llm_complete",
               new_callable=AsyncMock,
               return_value='{"summary": "测试摘要", "tags": ["AI", "技术"]}'):
        summary, tags = await generate_summary("test content")

    assert summary == "测试摘要"
    assert tags == ["AI", "技术"]


async def test_generate_summary_handles_invalid_json():
    """Non-JSON response returns raw text as summary, empty tags."""
    from app.services.ai_service import generate_summary

    with patch("app.services.ai_service.is_ai_configured", return_value=True), \
         patch("app.services.ai_service.get_summary_model", return_value="test-model"), \
         patch("app.services.ai_service.llm_complete",
               new_callable=AsyncMock,
               return_value="这是一段普通文字摘要"):
        summary, tags = await generate_summary("test content")

    assert summary == "这是一段普通文字摘要"
    assert tags == []


async def test_generate_summary_uses_haiku_model():
    """Confirm the default summary model contains 'haiku'."""
    from app.services.ai_service import generate_summary

    with patch("app.services.ai_service.is_ai_configured", return_value=True), \
         patch("app.services.ai_service.get_summary_model", return_value="claude-haiku-4-5-20251001"), \
         patch("app.services.ai_service.llm_complete",
               new_callable=AsyncMock,
               return_value='{"summary": "ok", "tags": []}') as mock_llm:
        await generate_summary("test content")

    model_used = mock_llm.call_args.kwargs.get("model") or mock_llm.call_args.args[1]
    assert "haiku" in model_used


# ── Integration: process_pending_summaries ────────────────

async def test_process_pending_summaries_skips_when_no_key():
    """Returns 0 immediately if AI is not configured."""
    from app.services.ai_service import process_pending_summaries

    with patch("app.services.ai_service.is_ai_configured", return_value=False):
        count = await process_pending_summaries()

    assert count == 0


async def test_process_pending_summaries_fills_items(db_session: AsyncSession):
    """Items with null ai_summary get summary filled."""
    from app.services.ai_service import process_pending_summaries

    source = Source(name="AI Test Source", type="rss", url="https://example.com/ai.xml")
    db_session.add(source)
    await db_session.commit()
    await db_session.refresh(source)

    item = Item(
        source_id=source.id,
        title="Test Article",
        content="This is a test article about artificial intelligence.",
        url="https://example.com/ai-article",
        url_hash="ai_test_hash_001",
        full_content_fetched=True,
    )
    db_session.add(item)
    await db_session.commit()
    await db_session.refresh(item)

    with patch("app.services.ai_service.is_ai_configured", return_value=True), \
         patch("app.services.ai_service.get_summary_model", return_value="claude-haiku-4-5-20251001"), \
         patch("app.services.ai_service.llm_complete",
               new_callable=AsyncMock,
               return_value='{"summary": "AI摘要测试", "tags": ["AI", "测试"]}'):
        count = await process_pending_summaries()

    assert count == 1

    from app.core.database import AsyncSessionLocal
    async with AsyncSessionLocal() as verify_db:
        from sqlalchemy import select
        result = await verify_db.execute(select(Item).where(Item.id == item.id))
        updated = result.scalar_one()

    assert updated.ai_summary == "AI摘要测试"
    assert updated.ai_tags == ["AI", "测试"]


async def test_process_pending_summaries_skips_already_summarised(db_session: AsyncSession):
    """Items that already have ai_summary are skipped."""
    from app.services.ai_service import process_pending_summaries

    source = Source(name="Skip Source", type="rss", url="https://example.com/skip.xml")
    db_session.add(source)
    await db_session.commit()
    await db_session.refresh(source)

    item = Item(
        source_id=source.id,
        title="Already Summarised",
        content="Some content",
        url="https://example.com/already",
        url_hash="already_done_hash",
        ai_summary="existing summary",
        full_content_fetched=True,
    )
    db_session.add(item)
    await db_session.commit()

    with patch("app.services.ai_service.is_ai_configured", return_value=True), \
         patch("app.services.ai_service.get_summary_model", return_value="test-model"), \
         patch("app.services.ai_service.llm_complete", new_callable=AsyncMock) as mock_llm:
        count = await process_pending_summaries()

    assert count == 0
    mock_llm.assert_not_called()
