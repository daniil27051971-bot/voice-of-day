from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models import Category
from app.schemas.question import CategoryPublic


router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategoryPublic])
def list_categories(db: Session = Depends(get_db)):
    categories = db.scalars(
        select(Category).order_by(Category.name.asc())
    ).all()

    return [
        CategoryPublic(id=category.id, name=category.name, slug=category.slug)
        for category in categories
    ]
