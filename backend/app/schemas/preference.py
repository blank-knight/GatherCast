from datetime import datetime

from pydantic import BaseModel


class PreferenceUpdate(BaseModel):
    interest_keywords: list[str] | None = None
    interest_topics: list[str] | None = None
    summary_language: str | None = None


class PreferenceResponse(BaseModel):
    id: int
    interest_keywords: list[str]
    interest_topics: list[str]
    summary_language: str
    updated_at: datetime

    model_config = {"from_attributes": True}
