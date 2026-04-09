from sqlalchemy import func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.item import Item


async def search(
    db: AsyncSession,
    query: str,
    page: int = 1,
    size: int = 20,
) -> tuple[list[Item], int]:
    """
    Full-text search across title, content, and ai_summary using pg_trgm ILIKE.
    Returns (items, total). Items ordered by relevance (number of matching fields desc).
    """
    if not query or not query.strip():
        return [], 0

    pattern = f"%{query.strip()}%"

    from sqlalchemy import select, cast, Integer

    title_match = Item.title.ilike(pattern)
    content_match = Item.content.ilike(pattern)
    summary_match = Item.ai_summary.ilike(pattern)

    where_clause = or_(title_match, content_match, summary_match)

    # Score: sum of matching fields (title=2, content=1, summary=1)
    relevance = (
        cast(title_match, Integer) * 2
        + cast(content_match, Integer)
        + cast(summary_match, Integer)
    )

    count_stmt = select(func.count()).select_from(Item).where(where_clause)
    total_result = await db.execute(count_stmt)
    total = total_result.scalar_one()

    offset = (page - 1) * size
    stmt = (
        select(Item)
        .where(where_clause)
        .order_by(relevance.desc(), Item.fetched_at.desc())
        .offset(offset)
        .limit(size)
    )
    result = await db.execute(stmt)
    items = list(result.scalars().all())

    return items, total
