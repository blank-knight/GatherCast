import json

import httpx
from loguru import logger

from app.publishers.base_publisher import BasePublisher, PublishResult


class CustomPublisher(BasePublisher):
    """
    Generic HTTP publisher: user configures URL, headers (JSON), and body template.
    Template supports {{title}} and {{content}} placeholders.
    """

    async def publish(self, title: str, content_md: str, credentials: dict) -> PublishResult:
        url = credentials.get("url")
        if not url:
            return PublishResult(ok=False, error_msg="No URL configured")

        headers = credentials.get("headers", {})
        if isinstance(headers, str):
            try:
                headers = json.loads(headers)
            except json.JSONDecodeError:
                headers = {}

        body_template = credentials.get("body_template", '{"title": "{{title}}", "content": "{{content}}"}')
        body_str = body_template.replace("{{title}}", title).replace("{{content}}", content_md)

        try:
            body = json.loads(body_str)
        except json.JSONDecodeError:
            # Fall back to plain string body
            body = body_str

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                if isinstance(body, dict):
                    resp = await client.post(url, json=body, headers=headers)
                else:
                    resp = await client.post(url, content=body, headers=headers)
                resp.raise_for_status()
                return PublishResult(ok=True, platform_url=url)
        except httpx.HTTPStatusError as e:
            msg = f"HTTP {e.response.status_code}: {e.response.text[:200]}"
            logger.warning(f"Custom publish failed: {msg}")
            return PublishResult(ok=False, error_msg=msg)
        except Exception as e:
            logger.warning(f"Custom publish error: {e}")
            return PublishResult(ok=False, error_msg=str(e))
