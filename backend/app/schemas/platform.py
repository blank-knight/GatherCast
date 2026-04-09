from datetime import datetime
from typing import Any

from pydantic import BaseModel, field_validator


class PlatformCreate(BaseModel):
    name: str
    type: str
    credentials: dict[str, Any] = {}  # plaintext, will be encrypted before storage
    is_active: bool = True

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        allowed = {"twitter", "webhook", "xiaohongshu", "custom"}
        if v not in allowed:
            raise ValueError(f"type must be one of {allowed}")
        return v


class PlatformUpdate(BaseModel):
    name: str | None = None
    credentials: dict[str, Any] | None = None
    is_active: bool | None = None


class PlatformResponse(BaseModel):
    id: int
    name: str
    type: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
