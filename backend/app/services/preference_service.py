from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_preference import UserPreference
from app.schemas.preference import PreferenceUpdate


async def get_or_create_preference(db: AsyncSession) -> UserPreference:
    """Return the single user preference record, creating it if absent."""
    result = await db.execute(select(UserPreference).limit(1))
    pref = result.scalar_one_or_none()
    if not pref:
        pref = UserPreference(interest_keywords=[], interest_topics=[], summary_language="zh", enable_ai_summary=True)
        db.add(pref)
        await db.commit()
        await db.refresh(pref)
    return pref


async def update_preference(db: AsyncSession, body: PreferenceUpdate) -> UserPreference:
    pref = await get_or_create_preference(db)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(pref, field, value)
    await db.commit()
    await db.refresh(pref)
    return pref
