import httpx
from loguru import logger

from app.publishers.base_publisher import BasePublisher, PublishResult


class WebhookPublisher(BasePublisher):
    """POST article JSON to a configured webhook URL."""

    async def publish(self, title: str, content_md: str, credentials: dict) -> PublishResult:
        url = credentials.get("url")
        if not url:
            return PublishResult(ok=False, error_msg="No URL in credentials")

        headers = credentials.get("headers", {})
        payload = {
            "title": title,
            "content": content_md,
        }
        token = credentials.get("token")
        if token:
            headers["Authorization"] = f"Bearer {token}"

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
                platform_url = resp.json().get("url", url) if resp.content else url
                return PublishResult(ok=True, platform_url=platform_url)
        except httpx.HTTPStatusError as e:
            msg = f"HTTP {e.response.status_code}: {e.response.text[:200]}"
            logger.warning(f"Webhook publish failed: {msg}")
            return PublishResult(ok=False, error_msg=msg)
        except Exception as e:
            logger.warning(f"Webhook publish error: {e}")
            return PublishResult(ok=False, error_msg=str(e))
