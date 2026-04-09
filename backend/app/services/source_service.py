from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.source import Source
from app.schemas.source import SourceCreate, SourceUpdate


async def create_source(db: AsyncSession, data: SourceCreate) -> Source:
    source = Source(**data.model_dump())
    db.add(source)
    await db.commit()
    await db.refresh(source)
    return source


async def get_sources(db: AsyncSession) -> list[Source]:
    result = await db.execute(select(Source).order_by(Source.created_at.desc()))
    return list(result.scalars().all())


async def get_source_by_id(db: AsyncSession, source_id: int) -> Source | None:
    result = await db.execute(select(Source).where(Source.id == source_id))
    return result.scalar_one_or_none()


async def update_source(
    db: AsyncSession, source_id: int, data: SourceUpdate
) -> Source | None:
    source = await get_source_by_id(db, source_id)
    if not source:
        return None
    updates = data.model_dump(exclude_none=True)
    for field, value in updates.items():
        setattr(source, field, value)
    await db.commit()
    await db.refresh(source)
    return source


async def delete_source(db: AsyncSession, source_id: int) -> bool:
    source = await get_source_by_id(db, source_id)
    if not source:
        return False
    await db.delete(source)
    await db.commit()
    return True
