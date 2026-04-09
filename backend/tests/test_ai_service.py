"""Tests for AI summary service."""
from unittest.mock import MagicMock, patch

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
    """If ANTHROPIC_API_KEY is empty, returns empty strings."""
    from app.services.ai_service import generate_summary

    with patch("app.services.ai_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        summary, tags = await generate_summary("some content")

    assert summary == ""
    assert tags == []


async def test_generate_summary_parses_json_response():
    """Valid JSON response is correctly parsed."""
    from app.services.ai_service import generate_summary

    mock_response = MagicMock()
    mock_response.content = [MagicMock(text='{"summary": "测试摘要", "tags": ["AI", "技术"]}')]

    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_response

    with patch("app.services.ai_service.settings") as mock_settings, \
         patch("app.services.ai_service._get_client", return_value=mock_client):
        mock_settings.anthropic_api_key = "test-key"
        summary, tags = await generate_summary("test content")

    assert summary == "测试摘要"
    assert tags == ["AI", "技术"]


async def test_generate_summary_handles_invalid_json():
    """Non-JSON response returns raw text as summary, empty tags."""
    from app.services.ai_service import generate_summary

    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="这是一段普通文字摘要")]

    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_response

    with patch("app.services.ai_service.settings") as mock_settings, \
         patch("app.services.ai_service._get_client", return_value=mock_client):
        mock_settings.anthropic_api_key = "test-key"
        summary, tags = await generate_summary("test content")

    assert summary == "这是一段普通文字摘要"
    assert tags == []


async def test_generate_summary_uses_haiku_model():
    """Confirm the model used is claude-haiku (cost-efficient)."""
    from app.services.ai_service import generate_summary

    mock_response = MagicMock()
    mock_response.content = [MagicMock(text='{"summary": "ok", "tags": []}')]

    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_response

    with patch("app.services.ai_service.settings") as mock_settings, \
         patch("app.services.ai_service._get_client", return_value=mock_client):
        mock_settings.anthropic_api_key = "test-key"
        await generate_summary("test content")

    call_kwargs = mock_client.messages.create.call_args
    assert "haiku" in call_kwargs.kwargs.get("model", "") or \
           "haiku" in call_kwargs.args[0] if call_kwargs.args else False or \
           "haiku" in str(call_kwargs)


# ── Integration: process_pending_summaries ────────────────

async def test_process_pending_summaries_skips_when_no_key():
    """Returns 0 immediately if API key is not configured."""
    from app.services.ai_service import process_pending_summaries

    with patch("app.services.ai_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        count = await process_pending_summaries()

    assert count == 0


async def test_process_pending_summaries_fills_items(db_session: AsyncSession):
    """Items with null ai_summary get summary filled."""
    from app.services.ai_service import process_pending_summaries

    # Create a source + items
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

    mock_response = MagicMock()
    mock_response.content = [
        MagicMock(text='{"summary": "AI摘要测试", "tags": ["AI", "测试"]}')
    ]
    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_response

    with patch("app.services.ai_service.settings") as mock_settings, \
         patch("app.services.ai_service._get_client", return_value=mock_client):
        mock_settings.anthropic_api_key = "test-key"
        count = await process_pending_summaries()

    assert count == 1

    # Verify DB was updated
    from app.core.database import AsyncSessionLocal
    async with AsyncSessionLocal() as verify_db:
        from sqlalchemy import select
        result = await verify_db.execute(
            select(Item).where(Item.id == item.id)
        )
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

    mock_client = MagicMock()

    with patch("app.services.ai_service.settings") as mock_settings, \
         patch("app.services.ai_service._get_client", return_value=mock_client):
        mock_settings.anthropic_api_key = "test-key"
        count = await process_pending_summaries()

    assert count == 0
    mock_client.messages.create.assert_not_called()
