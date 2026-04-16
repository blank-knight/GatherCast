from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.source import SourceCreate, SourceResponse, SourceUpdate
from app.services import source_service

router = APIRouter(prefix="/api/v1/sources", tags=["sources"])


def _ok(data):
    return {"data": data, "error": None}


@router.get("", response_model=dict)
async def list_sources(db: AsyncSession = Depends(get_db)):
    sources = await source_service.get_sources(db)
    return _ok([SourceResponse.model_validate(s) for s in sources])


@router.post("", response_model=dict, status_code=201)
async def create_source(body: SourceCreate, db: AsyncSession = Depends(get_db)):
    source = await source_service.create_source(db, body)
    return _ok(SourceResponse.model_validate(source))


@router.get("/{source_id}", response_model=dict)
async def get_source(source_id: int, db: AsyncSession = Depends(get_db)):
    source = await source_service.get_source_by_id(db, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    return _ok(SourceResponse.model_validate(source))


@router.patch("/{source_id}", response_model=dict)
async def update_source(
    source_id: int, body: SourceUpdate, db: AsyncSession = Depends(get_db)
):
    source = await source_service.update_source(db, source_id, body)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    return _ok(SourceResponse.model_validate(source))


@router.delete("/{source_id}", response_model=dict)
async def delete_source(source_id: int, db: AsyncSession = Depends(get_db)):
    deleted = await source_service.delete_source(db, source_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Source not found")
    return _ok({"deleted": True})


@router.post("/{source_id}/fetch", response_model=dict)
async def trigger_fetch(source_id: int, background_tasks: BackgroundTasks):
    """Manually trigger a fetch for a source (for testing)."""
    from app.services.fetcher_service import fetch_and_store
    background_tasks.add_task(fetch_and_store, source_id)
    return _ok({"triggered": True, "source_id": source_id})


@router.post("/fetch-all", response_model=dict)
async def trigger_fetch_all(background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    """Manually trigger a fetch for all sources."""
    from app.services.fetcher_service import fetch_and_store
    sources = await source_service.get_sources(db)
    active_sources = [s for s in sources if s.is_active]
    
    for source in active_sources:
        background_tasks.add_task(fetch_and_store, source.id)
    
    return _ok({"triggered": True, "source_count": len(active_sources)})
