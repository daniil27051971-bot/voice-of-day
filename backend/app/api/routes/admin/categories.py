from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.admin import (
    AdminCategoryCreate,
    AdminCategoryItem,
    AdminCategoryUpdate,
)
from app.services import admin_category_service


router = APIRouter(prefix="/categories")


@router.get("", response_model=list[AdminCategoryItem])
def list_categories(db: Session = Depends(get_db)):
    return admin_category_service.list_categories(db)


@router.post("", response_model=AdminCategoryItem, status_code=201)
def create_category(
    payload: AdminCategoryCreate,
    db: Session = Depends(get_db),
):
    category = admin_category_service.create_category(db, payload)
    return AdminCategoryItem(
        id=category.id,
        name=category.name,
        slug=category.slug,
        questions_count=0,
    )


@router.put("/{category_id}", response_model=AdminCategoryItem)
def update_category(
    category_id: int,
    payload: AdminCategoryUpdate,
    db: Session = Depends(get_db),
):
    category = admin_category_service.update_category(db, category_id, payload)
    return AdminCategoryItem(
        id=category.id,
        name=category.name,
        slug=category.slug,
        questions_count=0,
    )


@router.delete("/{category_id}", status_code=204)
def delete_category(category_id: int, db: Session = Depends(get_db)) -> None:
    admin_category_service.delete_category(db, category_id)
