import asyncio

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.platform import Platform
from app.models.post import Post
from app.models.publish_log import PublishLog
from app.publishers.base_publisher import PublishResult
from app.services.platform_service import get_credentials


def _get_publisher(platform_type: str):
    if platform_type == "webhook":
        from app.publishers.webhook_publisher import WebhookPublisher
        return WebhookPublisher()
    if platform_type == "custom":
        from app.publishers.custom_publisher import CustomPublisher
        return CustomPublisher()
    if platform_type == "twitter":
        from app.publishers.twitter_publisher import TwitterPublisher
        return TwitterPublisher()
    if platform_type == "xiaohongshu":
        from app.publishers.xiaohongshu_publisher import XiaohongshuPublisher
        return XiaohongshuPublisher()
    return None


async def _publish_to_one(
    db: AsyncSession,
    post: Post,
    platform: Platform,
) -> PublishLog:
    credentials = await get_credentials(db, platform.id)
    publisher = _get_publisher(platform.type)

    if publisher is None:
        result = PublishResult(ok=False, error_msg=f"No publisher for type '{platform.type}'")
    else:
        try:
            result = await publisher.publish(post.title, post.content_md, credentials)
        except Exception as e:
            logger.error(f"Publish error (post={post.id}, platform={platform.id}): {e}")
            result = PublishResult(ok=False, error_msg=str(e))

    log = PublishLog(
        post_id=post.id,
        platform_id=platform.id,
        platform_url=result.platform_url or None,
        status="success" if result.ok else "failed",
        error_msg=result.error_msg or None,
    )
    return log


async def publish_post(
    db: AsyncSession,
    post_id: int,
    platform_ids: list[int],
) -> list[dict]:
    """
    Publish a post to multiple platforms concurrently.
    Returns a list of publish result dicts.
    """
    post = await db.get(Post, post_id)
    if not post:
        raise ValueError(f"Post {post_id} not found")

    platforms = []
    for pid in platform_ids:
        platform = await db.get(Platform, pid)
        if platform:
            platforms.append(platform)
        else:
            logger.warning(f"Platform {pid} not found, skipping")

    # Concurrent publish
    logs = await asyncio.gather(
        *[_publish_to_one(db, post, p) for p in platforms],
        return_exceptions=True,
    )

    results = []
    for platform, log in zip(platforms, logs):
        if isinstance(log, Exception):
            log = PublishLog(
                post_id=post.id,
                platform_id=platform.id,
                status="failed",
                error_msg=str(log),
            )
        db.add(log)
        results.append({
            "platform_id": platform.id,
            "platform_name": platform.name,
            "status": log.status,
            "platform_url": log.platform_url,
            "error_msg": log.error_msg,
        })

    # Mark post as published if all succeeded
    if all(r["status"] == "success" for r in results):
        post.status = "published"

    await db.commit()
    return results
