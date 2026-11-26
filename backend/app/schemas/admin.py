from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.question import CategoryPublic, OptionPublic, Results
from app.schemas.suggestion import SuggestionPublic


def _normalize_options(values: list[str]) -> list[str]:
    normalized = [value.strip() for value in values]
    if any(not value for value in normalized):
        raise ValueError("Вариант ответа не может быть пустым")
    if any(len(value) > 100 for value in normalized):
        raise ValueError("Вариант ответа должен быть не длиннее 100 символов")
    lowered = [value.lower() for value in normalized]
    if len(set(lowered)) != len(lowered):
        raise ValueError("Варианты ответа не должны повторяться")
    return normalized


class AdminQuestionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=10, max_length=200)
    category_id: int = Field(gt=0)
    options: list[str] = Field(min_length=2, max_length=4)
    publish_date: date | None = None
    slug: str | None = Field(default=None, max_length=80)

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        title = value.strip()
        if len(title) < 10 or len(title) > 200:
            raise ValueError("Заголовок должен быть от 10 до 200 символов")
        return title

    @field_validator("options")
    @classmethod
    def validate_options(cls, values):
        return _normalize_options(values)


class AdminQuestionUpdate(AdminQuestionCreate):
    pass


class PublishRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    publish_date: date | None = None


class AdminQuestionListItem(BaseModel):
    id: int
    slug: str
    title: str
    status: str
    publish_date: date | None
    category: CategoryPublic
    options: list[OptionPublic]
    votes_count: int
    suggestion_id: int | None


class AdminQuestion(BaseModel):
    id: int
    slug: str
    title: str
    status: str
    publish_date: date | None
    category: CategoryPublic
    options: list[OptionPublic]
    votes_count: int
    suggestion_id: int | None
    results: Results
    created_at: datetime
    updated_at: datetime
    published_at: datetime | None
    archived_at: datetime | None


class AdminQuestionPage(BaseModel):
    items: list[AdminQuestionListItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class AdminCategoryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=50)
    slug: str = Field(min_length=1, max_length=60)

    @field_validator("name", "slug")
    @classmethod
    def strip_value(cls, value: str) -> str:
        return value.strip()


class AdminCategoryUpdate(AdminCategoryCreate):
    pass


class AdminCategoryItem(BaseModel):
    id: int
    name: str
    slug: str
    questions_count: int


class AdminUserShort(BaseModel):
    id: int
    username: str


class AdminSuggestionItem(SuggestionPublic):
    user: AdminUserShort
    moderated_at: datetime | None
    question_id: int | None


class AdminSuggestionPage(BaseModel):
    items: list[AdminSuggestionItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class ApproveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str | None = Field(default=None, max_length=500)


class RejectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str = Field(min_length=3, max_length=500)


class AdminUserItem(BaseModel):
    id: int
    email: str
    username: str
    role: str
    created_at: datetime
    votes_count: int


class AdminUserPage(BaseModel):
    items: list[AdminUserItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class RoleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: str

    @field_validator("role")
    @classmethod
    def validate_role(cls, value: str) -> str:
        if value not in {"user", "admin"}:
            raise ValueError("Роль должна быть user или admin")
        return value


class ActivityDay(BaseModel):
    date: date
    voters: int
    votes: int


class PopularCategory(BaseModel):
    category_id: int
    name: str
    votes: int


class AnalyticsTotals(BaseModel):
    users: int
    votes: int
    questions_by_status: dict[str, int]
    suggestions_by_status: dict[str, int]
    feedback_count: int
    average_rating: float | None


class AnalyticsResponse(BaseModel):
    totals: AnalyticsTotals
    activity_last_30_days: list[ActivityDay]
    popular_categories: list[PopularCategory]


class AdminFeedbackItem(BaseModel):
    username: str
    rating: int
    is_clear: bool
    comment: str | None
    created_at: datetime


class AdminFeedbackSummary(BaseModel):
    count: int
    average_rating: float | None
    positive_share: float | None
    unclear_share: float | None


class AdminFeedbackPage(BaseModel):
    summary: AdminFeedbackSummary
    items: list[AdminFeedbackItem]
    total: int
    page: int
    page_size: int
    total_pages: int
