from datetime import datetime

from pydantic import BaseModel


class ItemResponse(BaseModel):
    id: int
    source_id: int
    title: str
    content: str | None
    url: str
    author: str | None
    published_at: datetime | None
    fetched_at: datetime
    full_content_fetched: bool
    ai_summary: str | None
    ai_tags: list[str]
    relevance_score: float
    is_read: bool
    is_starred: bool

    model_config = {"from_attributes": True}


class ItemUpdate(BaseModel):
    is_read: bool | None = None
    is_starred: bool | None = None
