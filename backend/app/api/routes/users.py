from math import ceil

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.clock import get_today
from app.models import Achievement, User, UserAchievement
from app.schemas.profile import (
    AchievementItem,
    StatsResponse,
    VoteHistoryItem,
    VoteHistoryPage,
)
from app.services import achievement_service, stats_service


router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me/stats", response_model=StatsResponse)
def my_stats(
    today=Depends(get_today),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    metrics = stats_service.compute_metrics(db, current_user, today)
    achievement_service.evaluate_achievements(
        db,
        current_user.id,
        today,
        metrics=metrics,
    )

    return StatsResponse(
        total_votes=metrics.total_votes,
        current_streak=metrics.current_streak,
        longest_streak=metrics.longest_streak,
        missed_questions=metrics.missed_questions,
        against_majority_count=metrics.against_majority_count,
        against_majority_share=metrics.against_majority_share,
        today_status=metrics.today_status,
        member_since=metrics.member_since,
    )


@router.get("/me/votes", response_model=VoteHistoryPage)
def my_votes(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    today=Depends(get_today),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = stats_service.get_vote_history(
        db,
        current_user,
        today,
        page,
        page_size,
    )

    return VoteHistoryPage(
        items=[VoteHistoryItem(**item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size) if total else 0,
    )


@router.get("/me/achievements", response_model=list[AchievementItem])
def my_achievements(
    today=Depends(get_today),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    achievement_service.evaluate_achievements(db, current_user.id, today)

    achievements = db.scalars(
        select(Achievement).order_by(Achievement.id)
    ).all()
    earned_at = {
        row.achievement_id: row.earned_at
        for row in db.scalars(
            select(UserAchievement).where(
                UserAchievement.user_id == current_user.id
            )
        ).all()
    }

    return [
        AchievementItem(
            code=achievement.code,
            name=achievement.name,
            description=achievement.description,
            earned=achievement.id in earned_at,
            earned_at=earned_at.get(achievement.id),
        )
        for achievement in achievements
    ]
