"""AI Summary Service — batch-processes pending items with the configured LLM provider."""
import json

from loguru import logger
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.llm_client import get_summary_model, is_ai_configured, llm_complete
from app.models.item import Item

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


async def generate_summary(content: str) -> tuple[str, list[str]]:
    """Generate a Chinese summary and keyword tags for an article."""
    if not is_ai_configured():
        return "", []

    model = get_summary_model()
    if not model:
        logger.warning("AI_SUMMARY_MODEL not set for current provider — skipping summary")
        return "", []

    prompt = _SUMMARY_PROMPT.format(content=content[:4000])
    raw = await llm_complete(prompt, model=model, max_tokens=512)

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
    if not is_ai_configured():
        return 0

    model = get_summary_model()
    if not model:
        logger.warning("AI_SUMMARY_MODEL not configured — skipping batch summaries")
        return 0

    async with AsyncSessionLocal() as db:
        from app.services.preference_service import get_or_create_preference
        pref = await get_or_create_preference(db)
        
        # Check if AI summary is enabled in user preferences
        if not getattr(pref, 'enable_ai_summary', True):
            logger.debug("AI summary is disabled in user preferences — skipping batch summaries")
            return 0
            
        keywords = list(pref.interest_keywords or [])
        
        result = await db.execute(
            select(Item)
            .where(Item.ai_summary.is_(None))
            .where(Item.content.isnot(None))
            .order_by(Item.fetched_at.desc())
            .limit(_BATCH_SIZE)
        )
        items = result.scalars().all()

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
