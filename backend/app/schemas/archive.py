from datetime import date

from pydantic import BaseModel

from app.schemas.question import CategoryPublic, ResultsOption


class ArchiveItem(BaseModel):
    id: int
    slug: str
    title: str
    category: CategoryPublic
    publish_date: date
    total_votes: int
    options: list[ResultsOption]
    user_option_id: int | None


class ArchivePage(BaseModel):
    items: list[ArchiveItem]
    total: int
    page: int
    page_size: int
    total_pages: int
