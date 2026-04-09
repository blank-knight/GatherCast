from datetime import datetime
from typing import Any

from pydantic import BaseModel, HttpUrl, field_validator


class SourceCreate(BaseModel):
    name: str
    type: str
    url: str
    tags: list[str] = []
    fetch_interval_minutes: int = 60
    is_active: bool = True
    config: dict[str, Any] = {}

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        allowed = {"rss", "webpage", "xiaohongshu"}
        if v not in allowed:
            raise ValueError(f"type must be one of {allowed}")
        return v

    @field_validator("fetch_interval_minutes")
    @classmethod
    def validate_interval(cls, v: int) -> int:
        if v < 5:
            raise ValueError("fetch_interval_minutes must be >= 5")
        return v


class SourceUpdate(BaseModel):
    name: str | None = None
    tags: list[str] | None = None
    fetch_interval_minutes: int | None = None
    is_active: bool | None = None
    config: dict[str, Any] | None = None


class SourceResponse(BaseModel):
    id: int
    name: str
    type: str
    url: str
    tags: list[str]
    fetch_interval_minutes: int
    is_active: bool
    config: dict[str, Any]
    last_fetched_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}
