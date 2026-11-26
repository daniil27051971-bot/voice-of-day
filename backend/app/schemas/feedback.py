from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FeedbackCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rating: int = Field(ge=1, le=5)
    is_clear: bool
    comment: str | None = Field(default=None, max_length=500)


class FeedbackPublic(BaseModel):
    question_id: int
    rating: int
    is_clear: bool
    comment: str | None
    created_at: datetime
