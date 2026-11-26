from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.achievement import AchievementShort


class CategoryPublic(BaseModel):
    id: int
    name: str
    slug: str


class OptionPublic(BaseModel):
    id: int
    text: str
    position: int


class ResultsOption(BaseModel):
    option_id: int
    text: str
    position: int
    votes: int
    percent: int
    is_leader: bool


class Results(BaseModel):
    question_id: int
    total_votes: int
    options: list[ResultsOption]
    leader_option_ids: list[int]
    user_option_id: int | None
    user_choice_is_leading: bool | None


class QuestionDetail(BaseModel):
    id: int
    slug: str
    title: str
    category: CategoryPublic
    publish_date: date
    voting_state: str
    options: list[OptionPublic]
    has_voted: bool
    user_option_id: int | None
    results_visible: bool
    results: Results | None


class VoteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    option_id: int


class VoteResponse(BaseModel):
    question_id: int
    option_id: int
    voted_at: datetime
    results: Results
    new_achievements: list[AchievementShort] = Field(default_factory=list)
