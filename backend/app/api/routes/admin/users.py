from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_admin
from app.models import User, Vote
from app.schemas.admin import AdminUserItem, AdminUserPage, RoleUpdate
from app.services import admin_user_service


router = APIRouter(prefix="/users")


@router.get("", response_model=AdminUserPage)
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    role: str | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
):
    return admin_user_service.list_users(
        db,
        page=page,
        page_size=page_size,
        role=role,
        query=q,
    )


@router.patch("/{user_id}/role", response_model=AdminUserItem)
def change_role(
    user_id: int,
    payload: RoleUpdate,
    admin=Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = admin_user_service.change_role(
        db,
        admin=admin,
        user_id=user_id,
        payload=payload,
    )
    votes_count = db.scalar(
        select(func.count())
        .select_from(Vote)
        .where(Vote.user_id == user.id)
    ) or 0
    return AdminUserItem(
        id=user.id,
        email=user.email,
        username=user.username,
        role=user.role,
        created_at=user.created_at,
        votes_count=votes_count,
    )
