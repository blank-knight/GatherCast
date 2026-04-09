from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.post import PostCreate, PostResponse, PostUpdate
from app.services import post_service

router = APIRouter(prefix="/api/v1/posts", tags=["posts"])


def _ok(data):
    return {"data": data, "error": None}


@router.get("", response_model=dict)
async def list_posts(db: AsyncSession = Depends(get_db)):
    posts = await post_service.get_posts(db)
    return _ok([PostResponse.model_validate(p) for p in posts])


@router.post("", response_model=dict, status_code=201)
async def create_post(body: PostCreate, db: AsyncSession = Depends(get_db)):
    post = await post_service.create_post(db, body)
    return _ok(PostResponse.model_validate(post))


@router.get("/{post_id}", response_model=dict)
async def get_post(post_id: int, db: AsyncSession = Depends(get_db)):
    post = await post_service.get_post_by_id(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return _ok(PostResponse.model_validate(post))


@router.patch("/{post_id}", response_model=dict)
async def update_post(
    post_id: int, body: PostUpdate, db: AsyncSession = Depends(get_db)
):
    post = await post_service.update_post(db, post_id, body)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return _ok(PostResponse.model_validate(post))


@router.delete("/{post_id}", response_model=dict)
async def delete_post(post_id: int, db: AsyncSession = Depends(get_db)):
    deleted = await post_service.delete_post(db, post_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Post not found")
    return _ok({"deleted": True})
