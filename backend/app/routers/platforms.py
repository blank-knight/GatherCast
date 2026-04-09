import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.platform import PlatformCreate, PlatformResponse, PlatformUpdate
from app.services import platform_service

router = APIRouter(prefix="/api/v1/platforms", tags=["platforms"])


def _ok(data):
    return {"data": data, "error": None}


@router.get("", response_model=dict)
async def list_platforms(db: AsyncSession = Depends(get_db)):
    platforms = await platform_service.get_platforms(db)
    return _ok([PlatformResponse.model_validate(p) for p in platforms])


@router.post("", response_model=dict, status_code=201)
async def create_platform(body: PlatformCreate, db: AsyncSession = Depends(get_db)):
    platform = await platform_service.create_platform(db, body)
    return _ok(PlatformResponse.model_validate(platform))


@router.get("/{platform_id}", response_model=dict)
async def get_platform(platform_id: int, db: AsyncSession = Depends(get_db)):
    platform = await platform_service.get_platform_by_id(db, platform_id)
    if not platform:
        raise HTTPException(status_code=404, detail="Platform not found")
    return _ok(PlatformResponse.model_validate(platform))


@router.patch("/{platform_id}", response_model=dict)
async def update_platform(
    platform_id: int, body: PlatformUpdate, db: AsyncSession = Depends(get_db)
):
    platform = await platform_service.update_platform(db, platform_id, body)
    if not platform:
        raise HTTPException(status_code=404, detail="Platform not found")
    return _ok(PlatformResponse.model_validate(platform))


@router.delete("/{platform_id}", response_model=dict)
async def delete_platform(platform_id: int, db: AsyncSession = Depends(get_db)):
    deleted = await platform_service.delete_platform(db, platform_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Platform not found")
    return _ok({"deleted": True})


@router.post("/{platform_id}/test", response_model=dict)
async def test_platform(platform_id: int, db: AsyncSession = Depends(get_db)):
    """Test the platform connection using its stored credentials."""
    platform = await platform_service.get_platform_by_id(db, platform_id)
    if not platform:
        raise HTTPException(status_code=404, detail="Platform not found")

    creds = await platform_service.get_credentials(db, platform_id)

    if platform.type == "webhook" or platform.type == "custom":
        url = creds.get("url")
        if not url:
            return _ok({"ok": False, "message": "No URL configured"})
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(url, json={"test": True})
            return _ok({"ok": resp.status_code < 500, "status_code": resp.status_code})
        except Exception as e:
            return _ok({"ok": False, "message": str(e)})

    # For other types without a reachable API, just confirm credentials exist
    if not creds:
        return _ok({"ok": False, "message": "No credentials configured"})
    return _ok({"ok": True, "message": "Credentials present (not verified)"})
