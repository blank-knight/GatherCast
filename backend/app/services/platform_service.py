import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decrypt, encrypt
from app.models.platform import Platform
from app.schemas.platform import PlatformCreate, PlatformUpdate


def _encode_credentials(creds: dict) -> str:
    """Encrypt credentials dict to stored string."""
    return encrypt(json.dumps(creds))


def _decode_credentials(encrypted: str | None) -> dict:
    """Decrypt stored string back to dict."""
    if not encrypted:
        return {}
    try:
        return json.loads(decrypt(encrypted))
    except Exception:
        return {}


async def create_platform(db: AsyncSession, body: PlatformCreate) -> Platform:
    platform = Platform(
        name=body.name,
        type=body.type,
        encrypted_credentials=_encode_credentials(body.credentials),
        is_active=body.is_active,
    )
    db.add(platform)
    await db.commit()
    await db.refresh(platform)
    return platform


async def get_platforms(db: AsyncSession) -> list[Platform]:
    result = await db.execute(select(Platform).order_by(Platform.created_at.desc()))
    return list(result.scalars().all())


async def get_platform_by_id(db: AsyncSession, platform_id: int) -> Platform | None:
    return await db.get(Platform, platform_id)


async def update_platform(
    db: AsyncSession, platform_id: int, body: PlatformUpdate
) -> Platform | None:
    platform = await db.get(Platform, platform_id)
    if not platform:
        return None
    data = body.model_dump(exclude_unset=True)
    if "credentials" in data:
        platform.encrypted_credentials = _encode_credentials(data.pop("credentials"))
    for field, value in data.items():
        setattr(platform, field, value)
    await db.commit()
    await db.refresh(platform)
    return platform


async def delete_platform(db: AsyncSession, platform_id: int) -> bool:
    platform = await db.get(Platform, platform_id)
    if not platform:
        return False
    await db.delete(platform)
    await db.commit()
    return True


async def get_credentials(db: AsyncSession, platform_id: int) -> dict:
    """Return decrypted credentials for a platform (internal use only)."""
    platform = await db.get(Platform, platform_id)
    if not platform:
        return {}
    return _decode_credentials(platform.encrypted_credentials)
