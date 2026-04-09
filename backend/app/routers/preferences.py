from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.preference import PreferenceResponse, PreferenceUpdate
from app.services import preference_service

router = APIRouter(prefix="/api/v1/preferences", tags=["preferences"])


def _ok(data):
    return {"data": data, "error": None}


@router.get("", response_model=dict)
async def get_preferences(db: AsyncSession = Depends(get_db)):
    pref = await preference_service.get_or_create_preference(db)
    return _ok(PreferenceResponse.model_validate(pref))


@router.patch("", response_model=dict)
async def update_preferences(
    body: PreferenceUpdate, db: AsyncSession = Depends(get_db)
):
    pref = await preference_service.update_preference(db, body)
    return _ok(PreferenceResponse.model_validate(pref))
