from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.post import Post
from app.schemas.post import PostCreate, PostUpdate


async def create_post(db: AsyncSession, body: PostCreate) -> Post:
    post = Post(
        title=body.title,
        content_md=body.content_md,
        status=body.status,
    )
    db.add(post)
    await db.commit()
    await db.refresh(post)
    return post


async def get_posts(db: AsyncSession) -> list[Post]:
    result = await db.execute(select(Post).order_by(Post.updated_at.desc()))
    return list(result.scalars().all())


async def get_post_by_id(db: AsyncSession, post_id: int) -> Post | None:
    return await db.get(Post, post_id)


async def update_post(db: AsyncSession, post_id: int, body: PostUpdate) -> Post | None:
    post = await db.get(Post, post_id)
    if not post:
        return None
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(post, field, value)
    await db.commit()
    await db.refresh(post)
    return post


async def delete_post(db: AsyncSession, post_id: int) -> bool:
    post = await db.get(Post, post_id)
    if not post:
        return False
    await db.delete(post)
    await db.commit()
    return True
