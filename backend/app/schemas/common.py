from datetime import datetime

from pydantic import BaseModel


class BaseResponse(BaseModel):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    size: int
    pages: int
