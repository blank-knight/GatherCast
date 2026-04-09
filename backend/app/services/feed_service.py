from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.item import Item


async def get_feed(
    db: AsyncSession,
    page: int = 1,
    size: int = 20,
    source_ids: list[int] | None = None,
    tags: list[str] | None = None,
    is_read: bool | None = None,
    is_starred: bool | None = None,
    date_from: datetime | None = None,
) -> tuple[list[Item], int]:
    """
    Return (items, total) for the given filters.
    Ordered by fetched_at desc (newest first).
    """
    from sqlalchemy import func

    stmt = select(Item)
    count_stmt = select(func.count()).select_from(Item)

    if source_ids:
        stmt = stmt.where(Item.source_id.in_(source_ids))
        count_stmt = count_stmt.where(Item.source_id.in_(source_ids))
    if is_read is not None:
        stmt = stmt.where(Item.is_read == is_read)
        count_stmt = count_stmt.where(Item.is_read == is_read)
    if is_starred is not None:
        stmt = stmt.where(Item.is_starred == is_starred)
        count_stmt = count_stmt.where(Item.is_starred == is_starred)
    if date_from is not None:
        stmt = stmt.where(Item.fetched_at >= date_from)
        count_stmt = count_stmt.where(Item.fetched_at >= date_from)
    if tags:
        # Filter items whose ai_tags JSONB array contains any of the given tags
        from sqlalchemy.dialects.postgresql import JSONB
        from sqlalchemy import cast
        for tag in tags:
            stmt = stmt.where(
                Item.ai_tags.cast(JSONB).contains(cast([tag], JSONB))
            )
            count_stmt = count_stmt.where(
                Item.ai_tags.cast(JSONB).contains(cast([tag], JSONB))
            )

    total_result = await db.execute(count_stmt)
    total = total_result.scalar_one()

    offset = (page - 1) * size
    stmt = stmt.order_by(Item.fetched_at.desc()).offset(offset).limit(size)
    result = await db.execute(stmt)
    items = list(result.scalars().all())

    return items, total


async def get_item_detail(db: AsyncSession, item_id: int) -> Item | None:
    return await db.get(Item, item_id)


async def mark_read(db: AsyncSession, item_id: int, value: bool = True) -> Item | None:
    item = await db.get(Item, item_id)
    if not item:
        return None
    item.is_read = value
    await db.commit()
    await db.refresh(item)
    return item


async def mark_starred(db: AsyncSession, item_id: int, value: bool = True) -> Item | None:
    item = await db.get(Item, item_id)
    if not item:
        return None
    item.is_starred = value
    await db.commit()
    await db.refresh(item)
    return item
