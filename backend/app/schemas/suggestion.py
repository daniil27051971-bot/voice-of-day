from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.question import CategoryPublic


class SuggestionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=10, max_length=200)
    category_id: int = Field(gt=0)
    options: list[str] = Field(min_length=2, max_length=4)

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        title = value.strip()
        if len(title) < 10 or len(title) > 200:
            raise ValueError("Заголовок должен быть от 10 до 200 символов")
        return title

    @field_validator("options")
    @classmethod
    def validate_options(cls, values: list[str]) -> list[str]:
        normalized = [value.strip() for value in values]

        if any(not value for value in normalized):
            raise ValueError("Вариант ответа не может быть пустым")
        if any(len(value) > 100 for value in normalized):
            raise ValueError("Вариант ответа должен быть не длиннее 100 символов")

        lowered = [value.lower() for value in normalized]
        if len(set(lowered)) != len(lowered):
            raise ValueError("Варианты ответа не должны повторяться")

        return normalized


class SuggestionOptionPublic(BaseModel):
    position: int
    text: str


class SuggestionPublic(BaseModel):
    id: int
    title: str
    category: CategoryPublic
    options: list[SuggestionOptionPublic]
    status: str
    moderation_note: str | None
    question_slug: str | None
    created_at: datetime


class SuggestionPage(BaseModel):
    items: list[SuggestionPublic]
    total: int
    page: int
    page_size: int
    total_pages: int
