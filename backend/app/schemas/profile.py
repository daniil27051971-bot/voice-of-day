from datetime import date, datetime

from pydantic import BaseModel

from app.schemas.achievement import AchievementShort
from app.schemas.question import CategoryPublic


class StatsResponse(BaseModel):
    total_votes: int
    current_streak: int
    longest_streak: int
    missed_questions: int
    against_majority_count: int
    against_majority_share: float | None
    today_status: str
    member_since: date


class VoteHistoryItem(BaseModel):
    question_id: int
    slug: str
    title: str
    category: CategoryPublic
    publish_date: date
    option_id: int
    option_text: str
    result: str


class VoteHistoryPage(BaseModel):
    items: list[VoteHistoryItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class AchievementItem(AchievementShort):
    earned: bool
    earned_at: datetime | None
