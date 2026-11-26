from math import ceil

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import User, Vote
from app.schemas.admin import AdminUserItem, AdminUserPage, RoleUpdate


def list_users(
    session: Session,
    *,
    page: int,
    page_size: int,
    role: str | None = None,
    query: str | None = None,
) -> AdminUserPage:
    conditions = []
    if role:
        conditions.append(User.role == role)
    if query:
        pattern = f"%{query.strip()}%"
        conditions.append(
            User.email.ilike(pattern) | User.username.ilike(pattern)
        )

    total = session.scalar(
        select(func.count()).select_from(User).where(*conditions)
    ) or 0

    users = session.scalars(
        select(User)
        .where(*conditions)
        .order_by(User.created_at.desc(), User.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    user_ids = [user.id for user in users]
    votes_counts = {}
    if user_ids:
        votes_counts = dict(
            session.execute(
                select(Vote.user_id, func.count())
                .where(Vote.user_id.in_(user_ids))
                .group_by(Vote.user_id)
            ).all()
        )

    return AdminUserPage(
        items=[
            AdminUserItem(
                id=user.id,
                email=user.email,
                username=user.username,
                role=user.role,
                created_at=user.created_at,
                votes_count=votes_counts.get(user.id, 0),
            )
            for user in users
        ],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size) if total else 0,
    )


def change_role(
    session: Session,
    *,
    admin: User,
    user_id: int,
    payload: RoleUpdate,
) -> User:
    user = session.get(User, user_id)
    if user is None:
        raise AppError("user_not_found", "Пользователь не найден", 404)
    if user.id == admin.id:
        raise AppError(
            "cannot_change_own_role",
            "Нельзя изменить собственную роль",
            409,
        )

    user.role = payload.role
    session.flush()
    return user
