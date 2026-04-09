"""
Twitter/X publisher — posts a thread or truncated tweet via Twitter API v2.
Requires: bearer_token (app-only) or oauth tokens (user context).
"""
from loguru import logger

from app.publishers.base_publisher import BasePublisher, PublishResult

TWEET_MAX = 280


class TwitterPublisher(BasePublisher):
    async def publish(self, title: str, content_md: str, credentials: dict) -> PublishResult:
        bearer_token = credentials.get("bearer_token")
        if not bearer_token:
            return PublishResult(ok=False, error_msg="No bearer_token in credentials")

        # Build tweet text: title + truncated content
        text = f"{title}\n\n{content_md}"
        if len(text) > TWEET_MAX:
            text = text[: TWEET_MAX - 3] + "..."

        try:
            import httpx
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    "https://api.twitter.com/2/tweets",
                    json={"text": text},
                    headers={"Authorization": f"Bearer {bearer_token}"},
                )
                resp.raise_for_status()
                tweet_id = resp.json().get("data", {}).get("id", "")
                platform_url = f"https://twitter.com/i/web/status/{tweet_id}" if tweet_id else ""
                return PublishResult(ok=True, platform_url=platform_url)
        except Exception as e:
            logger.warning(f"Twitter publish error: {e}")
            return PublishResult(ok=False, error_msg=str(e))
