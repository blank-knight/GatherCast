"""AI Writing Assistant — polish, expand, shorten, rewrite, and summarize."""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.llm_client import get_assist_model, is_ai_configured, llm_complete
from app.core.database import get_db
from app.services.feed_service import get_feed
from datetime import datetime, timedelta

router = APIRouter(prefix="/api/v1/ai", tags=["ai"])

VALID_ACTIONS = {"polish", "expand", "shorten", "rewrite"}

ACTION_PROMPTS = {
    "polish": "请对以下文字进行润色，使其表达更流畅、专业，保持原意不变：\n\n{text}",
    "expand": "请对以下文字进行扩写，增加细节和论述，使内容更丰富（扩展到原来的 2 倍左右）：\n\n{text}",
    "shorten": "请对以下文字进行精简，去除冗余，保留核心观点（压缩到原来的 50% 左右）：\n\n{text}",
    "rewrite": "请用不同的表达方式改写以下文字，意思保持不变但用词和句式要有明显变化：\n\n{text}",
}


class AssistRequest(BaseModel):
    text: str
    action: str


class AssistResponse(BaseModel):
    result: str
    action: str


class SummaryResponse(BaseModel):
    summary: str
    item_count: int


def _ok(data):
    return {"data": data, "error": None}


@router.post("/assist", response_model=dict)
async def writing_assist(body: AssistRequest):
    if body.action not in VALID_ACTIONS:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid action. Must be one of: {', '.join(sorted(VALID_ACTIONS))}",
        )
    if not body.text.strip():
        raise HTTPException(status_code=422, detail="text must not be empty")
    if not is_ai_configured():
        raise HTTPException(
            status_code=503,
            detail="AI service not configured (AI_API_KEY / ANTHROPIC_API_KEY missing)",
        )

    model = get_assist_model()
    if not model:
        raise HTTPException(
            status_code=503,
            detail="AI_ASSIST_MODEL not configured for current provider",
        )

    prompt = ACTION_PROMPTS[body.action].format(text=body.text[:3000])
    result = await llm_complete(prompt, model=model, max_tokens=1024)
    return _ok(AssistResponse(result=result, action=body.action))


@router.get("/summarize-feed", response_model=dict)
async def summarize_feed(db: AsyncSession = Depends(get_db)):
    """Summarize all feed items from the past 24 hours."""
    if not is_ai_configured():
        raise HTTPException(
            status_code=503,
            detail="AI service not configured (AI_API_KEY / ANTHROPIC_API_KEY missing)",
        )

    model = get_assist_model()
    if not model:
        raise HTTPException(
            status_code=503,
            detail="AI_ASSIST_MODEL not configured for current provider",
        )

    # Get feed items from the past 24 hours
    date_from = datetime.utcnow() - timedelta(hours=24)
    items, total = await get_feed(db, page=1, size=50, date_from=date_from)

    if not items:
        raise HTTPException(
            status_code=404,
            detail="No feed items found in the past 24 hours",
        )

    # Prepare content for summarization
    feed_content = ""
    for item in items:
        feed_content += f"标题: {item.title}\n"
        if item.ai_summary:
            feed_content += f"摘要: {item.ai_summary}\n"
        elif item.content:
            feed_content += f"内容: {item.content[:200]}...\n"
        feed_content += f"来源: {item.source_id}\n"
        feed_content += f"时间: {item.fetched_at}\n"
        feed_content += "---\n"

    # Create summarization prompt
    prompt = f"请对以下信息流内容进行全面总结，包括主要话题、重要事件和趋势。使用简洁明了的语言，提供一个结构化的总结报告：\n\n{feed_content[:5000]}"

    # Generate summary
    summary = await llm_complete(prompt, model=model, max_tokens=2048)

    return _ok(SummaryResponse(summary=summary, item_count=len(items)))
