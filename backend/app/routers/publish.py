from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services import publish_service

router = APIRouter(prefix="/api/v1/publish", tags=["publish"])


class PublishRequest(BaseModel):
    post_id: int
    platform_ids: list[int]


def _ok(data):
    return {"data": data, "error": None}


@router.post("", response_model=dict)
async def publish(body: PublishRequest, db: AsyncSession = Depends(get_db)):
    if not body.platform_ids:
        raise HTTPException(status_code=422, detail="platform_ids must not be empty")

    try:
        results = await publish_service.publish_post(db, body.post_id, body.platform_ids)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return _ok(results)
