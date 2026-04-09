import asyncio
import hashlib
import time as _time
from datetime import datetime, timezone

import httpx
import trafilatura
from fastfeedparser import parse as parse_feed
from loguru import logger

from app.models.source import Source

# Max concurrent full-content fetches per batch (避免被封)
_SEMAPHORE = asyncio.Semaphore(5)


class ItemCreate:
    """Lightweight dataclass for items before DB insertion."""
    __slots__ = (
        "source_id", "title", "content", "url", "url_hash",
        "author", "published_at", "full_content_fetched",
    )

    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


def _make_hash(url: str) -> str:
    return hashlib.md5(url.encode()).hexdigest()


async def _fetch_full_content(url: str) -> str | None:
    """Fetch full article text via trafilatura with semaphore rate-limiting."""
    async with _SEMAPHORE:
        try:
            async with httpx.AsyncClient(
                timeout=15,
                follow_redirects=True,
                headers={"User-Agent": "Mozilla/5.0 (compatible; GatherCast/1.0)"},
            ) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                text = trafilatura.extract(resp.text, include_comments=False)
                return text
        except Exception as e:
            logger.warning(f"Full content fetch failed for {url}: {e}")
            return None


async def fetch_rss(source: Source) -> list[ItemCreate]:
    """
    Parse RSS/Atom feed, return list of ItemCreate.
    Step 1: fill content from RSS description immediately.
    Step 2: kick off background tasks to fetch full content via trafilatura.
    """
    try:
        async with httpx.AsyncClient(
            timeout=30,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (compatible; GatherCast/1.0)"},
        ) as client:
            resp = await client.get(source.url)
            resp.raise_for_status()
            feed_text = resp.text
    except Exception as e:
        logger.error(f"Failed to fetch RSS feed {source.url}: {e}")
        return []

    try:
        feed = parse_feed(feed_text)
    except Exception as e:
        logger.error(f"Failed to parse RSS feed {source.url}: {e}")
        return []

    items: list[ItemCreate] = []
    for entry in feed.entries:
        url = entry.get("link") or entry.get("id") or ""
        if not url:
            continue

        url_hash = _make_hash(url)

        # Use RSS description/summary as initial content
        content = (
            entry.get("summary")
            or entry.get("description")
            or entry.get("content", [{}])[0].get("value", "")
            or ""
        )

        # Parse published date
        published_at: datetime | None = None
        raw_date = entry.get("published") or entry.get("updated")
        if raw_date:
            try:
                if isinstance(raw_date, datetime):
                    published_at = raw_date if raw_date.tzinfo else raw_date.replace(tzinfo=timezone.utc)
                elif isinstance(raw_date, _time.struct_time):
                    published_at = datetime(
                        raw_date.tm_year, raw_date.tm_mon, raw_date.tm_mday,
                        raw_date.tm_hour, raw_date.tm_min, raw_date.tm_sec,
                        tzinfo=timezone.utc,
                    )
                else:
                    from email.utils import parsedate_to_datetime
                    published_at = parsedate_to_datetime(str(raw_date))
            except Exception:
                published_at = None

        items.append(ItemCreate(
            source_id=source.id,
            title=entry.get("title", "No Title").strip(),
            content=content.strip(),
            url=url,
            url_hash=url_hash,
            author=entry.get("author") or None,
            published_at=published_at,
            full_content_fetched=False,
        ))

    logger.info(f"RSS {source.name}: parsed {len(items)} entries")
    return items


async def enrich_content(items: list[ItemCreate]) -> None:
    """
    Background task: fetch full content for items where RSS only had a summary.
    Updates item.content and item.full_content_fetched in place.
    Called after items are already saved to DB (pass DB items, not ItemCreate).
    """
    tasks = [_fetch_full_content(item.url) for item in items]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    for item, result in zip(items, results):
        if isinstance(result, str) and result:
            item.content = result
            item.full_content_fetched = True
