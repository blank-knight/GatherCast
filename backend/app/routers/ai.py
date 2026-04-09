"""AI Writing Assistant — polish, expand, shorten, rewrite."""
import anthropic
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.config import settings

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
    if not settings.anthropic_api_key:
        raise HTTPException(
            status_code=503,
            detail="AI service not configured (ANTHROPIC_API_KEY missing)",
        )

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    prompt = ACTION_PROMPTS[body.action].format(text=body.text[:3000])

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )

    result = message.content[0].text.strip()
    return _ok(AssistResponse(result=result, action=body.action))
