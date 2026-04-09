"""
小红书 publisher — 通过用户提供的 cookie 模拟发布笔记。
无官方 API；用户需在设置页面提供登录 cookie。
"""
from loguru import logger

from app.publishers.base_publisher import BasePublisher, PublishResult


class XiaohongshuPublisher(BasePublisher):
    async def publish(self, title: str, content_md: str, credentials: dict) -> PublishResult:
        cookie = credentials.get("cookie")
        if not cookie:
            return PublishResult(ok=False, error_msg="No cookie in credentials")

        # NOTE: 小红书无公开发布 API。
        # 实际实现需逆向 Web 端 API（/api/sns/web/v1/feed/post），此处为占位。
        # 实现思路：
        # 1. 用 httpx + cookie 发送 POST /api/sns/web/v1/feed/post
        # 2. payload: {"title": ..., "content": ..., "note_type": 1}
        # 3. 解析响应中的 note_id 构建 platform_url
        logger.warning("XiaohongshuPublisher: 功能待完善，需提供 cookie 并逆向 Web API")
        return PublishResult(
            ok=False,
            error_msg="小红书发布功能待完善（需逆向 Web API），请使用 Webhook 代替",
        )
