from datetime import datetime, timezone

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.connectors.rss_connector import ItemCreate, enrich_content, fetch_rss
from app.core.database import AsyncSessionLocal
from app.core.redis import get_redis
from app.models.item import Item
from app.models.source import Source

REDIS_URL_HASH_KEY = "gathercast:url_hashes"


async def fetch_and_store(source_id: int) -> int:
    """
    Fetch new items for a source, deduplicate via Redis, store to DB.
    Returns number of new items stored.
    """
    async with AsyncSessionLocal() as db:
        source = await db.get(Source, source_id)
        if not source or not source.is_active:
            return 0

        # Dispatch to the right connector by type
        if source.type in ("rss", "webpage"):
            raw_items = await fetch_rss(source)
        else:
            logger.warning(f"No connector for source type: {source.type}")
            return 0

        if not raw_items:
            await _update_last_fetched(db, source)
            return 0

        redis = await get_redis()
        new_items: list[ItemCreate] = []

        for item in raw_items:
            # Redis SET dedup — O(1) per check
            if redis:
                already = await redis.sismember(REDIS_URL_HASH_KEY, item.url_hash)
                if already:
                    continue
            else:
                # Fallback: check DB
                result = await db.execute(
                    select(Item.id).where(Item.url_hash == item.url_hash).limit(1)
                )
                if result.scalar_one_or_none():
                    continue

            new_items.append(item)

        if not new_items:
            logger.info(f"Source {source.name}: no new items")
            await _update_last_fetched(db, source)
            return 0

        # Bulk insert — write RSS description as initial content
        db_items = [
            Item(
                source_id=item.source_id,
                title=item.title,
                content=item.content,
                url=item.url,
                url_hash=item.url_hash,
                author=item.author,
                published_at=item.published_at,
                full_content_fetched=False,
            )
            for item in new_items
        ]
        db.add_all(db_items)
        await db.flush()  # get IDs without committing yet

        # Register hashes in Redis
        if redis and new_items:
            await redis.sadd(REDIS_URL_HASH_KEY, *[i.url_hash for i in new_items])

        await _update_last_fetched(db, source)
        await db.commit()

        logger.info(f"Source {source.name}: stored {len(new_items)} new items")

    # Background: enrich with full content (outside the DB session)
    _schedule_enrich(db_items)

    return len(new_items)


def _schedule_enrich(db_items: list[Item]) -> None:
    """Fire-and-forget background task to fetch full article content."""
    import asyncio

    async def _run():
        async with AsyncSessionLocal() as db:
            for db_item in db_items:
                import httpx
                import trafilatura
                from app.connectors.rss_connector import _SEMAPHORE
                try:
                    async with _SEMAPHORE:
                        async with httpx.AsyncClient(
                            timeout=15, follow_redirects=True,
                            headers={"User-Agent": "Mozilla/5.0 (compatible; GatherCast/1.0)"},
                        ) as client:
                            resp = await client.get(db_item.url)
                            resp.raise_for_status()
                            text = trafilatura.extract(resp.text, include_comments=False)
                            if text:
                                item = await db.get(Item, db_item.id)
                                if item:
                                    item.content = text
                                    item.full_content_fetched = True
                except Exception as e:
                    logger.warning(f"Enrich failed for {db_item.url}: {e}")
            await db.commit()

    try:
        loop = asyncio.get_running_loop()
        loop.create_task(_run())
    except RuntimeError:
        pass  # No running loop, skip enrichment


async def _update_last_fetched(db: AsyncSession, source: Source) -> None:
    source.last_fetched_at = datetime.now(timezone.utc)
    await db.flush()


async def fetch_all_active_sources() -> None:
    """Called by scheduler: fetch all active sources concurrently."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Source.id).where(Source.is_active == True)  # noqa: E712
        )
        source_ids = list(result.scalars().all())

    if not source_ids:
        return

    import asyncio
    results = await asyncio.gather(
        *[fetch_and_store(sid) for sid in source_ids],
        return_exceptions=True,
    )
    total = sum(r for r in results if isinstance(r, int))
    logger.info(f"Scheduler: fetched {total} new items from {len(source_ids)} sources")
