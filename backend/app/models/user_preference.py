from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    interest_keywords: Mapped[list[str]] = mapped_column(JSONB, default=list)
    interest_topics: Mapped[list[str]] = mapped_column(JSONB, default=list)
    summary_language: Mapped[str] = mapped_column(String(10), default="zh")
    enable_ai_summary: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
