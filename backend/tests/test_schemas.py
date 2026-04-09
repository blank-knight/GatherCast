"""Unit tests for Pydantic schemas — serialization and validation."""
import pytest
from pydantic import ValidationError

from app.schemas.source import SourceCreate, SourceResponse, SourceUpdate
from app.schemas.item import ItemResponse, ItemUpdate
from app.schemas.post import PostCreate, PostUpdate, PostResponse
from app.schemas.platform import PlatformCreate, PlatformResponse, PlatformUpdate
from app.schemas.common import PaginatedResponse


# ── SourceCreate ──────────────────────────────────────────

class TestSourceCreate:
    def test_valid_rss(self):
        s = SourceCreate(name="Test Feed", type="rss", url="https://example.com/feed.xml")
        assert s.name == "Test Feed"
        assert s.type == "rss"
        assert s.tags == []
        assert s.fetch_interval_minutes == 60

    def test_valid_types(self):
        for t in ("rss", "webpage", "xiaohongshu"):
            s = SourceCreate(name="x", type=t, url="https://example.com")
            assert s.type == t

    def test_invalid_type(self):
        with pytest.raises(ValidationError):
            SourceCreate(name="x", type="twitter", url="https://example.com")

    def test_interval_too_small(self):
        with pytest.raises(ValidationError):
            SourceCreate(name="x", type="rss", url="https://example.com", fetch_interval_minutes=3)

    def test_custom_config(self):
        s = SourceCreate(
            name="小红书用户", type="xiaohongshu",
            url="https://www.xiaohongshu.com/user/xxx",
            config={"cookie": "a=1; b=2"}
        )
        assert s.config["cookie"] == "a=1; b=2"


class TestSourceUpdate:
    def test_partial_update(self):
        u = SourceUpdate(is_active=False)
        assert u.is_active is False
        assert u.name is None

    def test_empty_update(self):
        u = SourceUpdate()
        assert u.name is None
        assert u.tags is None


# ── ItemResponse ──────────────────────────────────────────

class TestItemResponse:
    def test_from_dict(self):
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        data = {
            "id": 1, "source_id": 2, "title": "Test Article",
            "content": "Full content", "url": "https://example.com/1",
            "author": "Alice", "published_at": now, "fetched_at": now,
            "full_content_fetched": True, "ai_summary": "Summary text",
            "ai_tags": ["AI", "Tech"], "relevance_score": 0.9,
            "is_read": False, "is_starred": True,
        }
        item = ItemResponse(**data)
        assert item.id == 1
        assert item.ai_tags == ["AI", "Tech"]
        assert item.is_starred is True

    def test_null_ai_summary(self):
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        item = ItemResponse(
            id=1, source_id=1, title="T", content=None, url="https://x.com",
            author=None, published_at=None, fetched_at=now,
            full_content_fetched=False, ai_summary=None,
            ai_tags=[], relevance_score=0.0, is_read=False, is_starred=False,
        )
        assert item.ai_summary is None
        assert item.content is None


class TestItemUpdate:
    def test_mark_read(self):
        u = ItemUpdate(is_read=True)
        assert u.is_read is True
        assert u.is_starred is None


# ── PostCreate / PostUpdate ───────────────────────────────

class TestPostSchemas:
    def test_create_defaults(self):
        p = PostCreate()
        assert p.title == ""
        assert p.status == "draft"

    def test_create_with_content(self):
        p = PostCreate(title="My Post", content_md="# Hello\nWorld")
        assert p.content_md == "# Hello\nWorld"

    def test_update_partial(self):
        u = PostUpdate(title="New Title")
        assert u.title == "New Title"
        assert u.content_md is None
        assert u.status is None


# ── PlatformCreate ────────────────────────────────────────

class TestPlatformCreate:
    def test_valid_types(self):
        for t in ("twitter", "webhook", "xiaohongshu", "custom"):
            p = PlatformCreate(name="x", type=t)
            assert p.type == t

    def test_invalid_type(self):
        with pytest.raises(ValidationError):
            PlatformCreate(name="x", type="instagram")

    def test_credentials_stored(self):
        p = PlatformCreate(
            name="My Webhook", type="webhook",
            credentials={"url": "https://hook.example.com", "secret": "abc123"}
        )
        assert p.credentials["url"] == "https://hook.example.com"


class TestPlatformUpdate:
    def test_partial(self):
        u = PlatformUpdate(is_active=False)
        assert u.is_active is False
        assert u.name is None


# ── PaginatedResponse ─────────────────────────────────────

class TestPaginatedResponse:
    def test_structure(self):
        r = PaginatedResponse(items=[1, 2, 3], total=10, page=1, size=3, pages=4)
        assert r.total == 10
        assert len(r.items) == 3
        assert r.pages == 4
