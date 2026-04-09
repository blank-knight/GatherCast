from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.item import ItemResponse
from app.services import search_service

router = APIRouter(prefix="/api/v1/search", tags=["search"])


def _ok(data, meta=None):
    return {"data": data, "error": None, "meta": meta}


@router.get("", response_model=dict)
async def search_items(
    q: str = Query(..., min_length=1, description="Search query"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    items, total = await search_service.search(db, query=q, page=page, size=size)
    return _ok(
        [ItemResponse.model_validate(i) for i in items],
        meta={"page": page, "size": size, "total": total, "query": q},
    )
