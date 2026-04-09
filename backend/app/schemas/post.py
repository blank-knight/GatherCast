from datetime import datetime

from pydantic import BaseModel


class PostCreate(BaseModel):
    title: str = ""
    content_md: str = ""
    status: str = "draft"


class PostUpdate(BaseModel):
    title: str | None = None
    content_md: str | None = None
    status: str | None = None


class PostResponse(BaseModel):
    id: int
    title: str
    content_md: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
