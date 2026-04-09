from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.item import ItemResponse
from app.services import feed_service

router = APIRouter(prefix="/api/v1/feed", tags=["feed"])


def _ok(data, meta=None):
    return {"data": data, "error": None, "meta": meta}


@router.get("", response_model=dict)
async def list_feed(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    source_ids: list[int] | None = Query(default=None),
    tags: list[str] | None = Query(default=None),
    is_read: bool | None = Query(default=None),
    is_starred: bool | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    items, total = await feed_service.get_feed(
        db, page=page, size=size,
        source_ids=source_ids, tags=tags,
        is_read=is_read, is_starred=is_starred,
        date_from=date_from,
    )
    return _ok(
        [ItemResponse.model_validate(i) for i in items],
        meta={"page": page, "size": size, "total": total},
    )


@router.get("/{item_id}", response_model=dict)
async def get_item(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await feed_service.get_item_detail(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return _ok(ItemResponse.model_validate(item))


@router.post("/{item_id}/read", response_model=dict)
async def mark_read(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await feed_service.mark_read(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return _ok(ItemResponse.model_validate(item))


@router.post("/{item_id}/unread", response_model=dict)
async def mark_unread(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await feed_service.mark_read(db, item_id, value=False)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return _ok(ItemResponse.model_validate(item))


@router.post("/{item_id}/star", response_model=dict)
async def mark_starred(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await feed_service.mark_starred(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return _ok(ItemResponse.model_validate(item))


@router.post("/{item_id}/unstar", response_model=dict)
async def mark_unstarred(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await feed_service.mark_starred(db, item_id, value=False)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return _ok(ItemResponse.model_validate(item))
