"""AI Summary Service — uses Claude claude-haiku-4-5 for cost-efficient batch processing."""
import json

import anthropic
from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.models.item import Item

# Max items to summarise per scheduler run
_BATCH_SIZE = 20

_SUMMARY_PROMPT = """\
你是一个信息摘要助手。请阅读以下文章内容，完成两件事：
1. 用中文写一段 3~5 句的摘要，概括文章核心观点和关键信息。
2. 提取 3~5 个关键词标签（中英文均可），以 JSON 数组格式返回。

请严格按照以下 JSON 格式输出，不要添加任何额外文字：
{{
  "summary": "你的摘要文字",
  "tags": ["标签1", "标签2", "标签3"]
}}

文章内容：
---
{content}
---"""


def _get_client() -> anthropic.Anthropic | None:
    if not settings.anthropic_api_key:
        logger.warning("ANTHROPIC_API_KEY not set — AI summaries disabled")
        return None
    return anthropic.Anthropic(api_key=settings.anthropic_api_key)


async def generate_summary(content: str) -> tuple[str, list[str]]:
    """
    Generate a Chinese summary and keyword tags for an article.
    Returns (summary_text, tags_list).
    Raises on API error.
    """
    client = _get_client()
    if client is None:
        return "", []

    prompt = _SUMMARY_PROMPT.format(content=content[:4000])  # cap to ~4k chars

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()
    try:
        parsed = json.loads(raw)
        summary = parsed.get("summary", "")
        tags = parsed.get("tags", [])
        if not isinstance(tags, list):
            tags = []
        return summary, [str(t) for t in tags]
    except json.JSONDecodeError:
        logger.warning(f"AI response was not valid JSON: {raw[:200]}")
        return raw, []


def _compute_relevance(text: str, keywords: list[str]) -> float:
    """Simple keyword match score: fraction of keywords found in text."""
    if not keywords or not text:
        return 0.0
    text_lower = text.lower()
    matches = sum(1 for kw in keywords if kw.lower() in text_lower)
    return round(matches / len(keywords), 3)


async def process_pending_summaries() -> int:
    """
    Batch-process items that have no AI summary yet.
    Also updates relevance_score based on user interest keywords.
    Returns number of items processed.
    Called by APScheduler every 10 minutes.
    """
    if not settings.anthropic_api_key:
        return 0

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Item)
            .where(Item.ai_summary.is_(None))
            .where(Item.content.isnot(None))
            .order_by(Item.fetched_at.desc())
            .limit(_BATCH_SIZE)
        )
        items = result.scalars().all()

        # Load user preferences for relevance scoring
        from app.services.preference_service import get_or_create_preference
        pref = await get_or_create_preference(db)
        keywords = list(pref.interest_keywords or [])

    if not items:
        logger.debug("AI summaries: no pending items")
        return 0

    processed = 0
    async with AsyncSessionLocal() as db:
        for item in items:
            try:
                content = item.content or item.title
                summary, tags = await generate_summary(content)
                if summary:
                    db_item = await db.get(Item, item.id)
                    if db_item:
                        db_item.ai_summary = summary
                        db_item.ai_tags = tags
                        combined = f"{item.title} {summary}"
                        db_item.relevance_score = _compute_relevance(combined, keywords)
                        processed += 1
            except Exception as e:
                logger.warning(f"AI summary failed for item {item.id}: {e}")
                continue
        await db.commit()

    logger.info(f"AI summaries: processed {processed}/{len(items)} items")
    return processed
