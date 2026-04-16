from datetime import datetime

from pydantic import BaseModel


class PreferenceUpdate(BaseModel):
    interest_keywords: list[str] | None = None
    interest_topics: list[str] | None = None
    summary_language: str | None = None
    enable_ai_summary: bool | None = None


class PreferenceResponse(BaseModel):
    id: int
    interest_keywords: list[str]
    interest_topics: list[str]
    summary_language: str
    enable_ai_summary: bool
    updated_at: datetime

    model_config = {"from_attributes": True}
