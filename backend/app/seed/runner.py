from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Achievement, Category, Option, Question
from app.seed.data import ACHIEVEMENTS, CATEGORIES, QUESTION_SPECS


FIRST_QUESTION_OFFSET = -59


class SeedForbiddenError(RuntimeError):
    pass


def seed_reference(session: Session) -> dict[str, int]:
    existing_codes = set(session.scalars(select(Achievement.code)).all())
    created = 0

    for item in ACHIEVEMENTS:
        if item["code"] in existing_codes:
            continue
        session.add(Achievement(**item))
        created += 1

    session.flush()
    return {"achievements": created}


def _seed_categories(session: Session) -> dict[str, Category]:
    existing = {category.slug: category for category in session.scalars(select(Category))}

    for item in CATEGORIES:
        if item["slug"] not in existing:
            category = Category(**item)
            session.add(category)
            existing[item["slug"]] = category

    session.flush()
    return existing


def _seed_questions(
    session: Session,
    today: date,
    categories: dict[str, Category],
    published_at: datetime,
) -> int:
    existing_slugs = set(session.scalars(select(Question.slug)).all())
    occupied_dates = set(
        session.scalars(
            select(Question.publish_date).where(
                Question.status == "published",
                Question.publish_date.is_not(None),
            )
        ).all()
    )
    created = 0

    for index, (category_slug, title, option_texts) in enumerate(QUESTION_SPECS):
        publish_date = today + timedelta(days=FIRST_QUESTION_OFFSET + index)
        slug = f"seed-{publish_date.isoformat()}"

        if slug in existing_slugs or publish_date in occupied_dates:
            continue

        question = Question(
            category_id=categories[category_slug].id,
            title=title,
            slug=slug,
            status="published",
            publish_date=publish_date,
            created_by=None,
            published_at=published_at,
        )
        question.options = [
            Option(text=text, position=position)
            for position, text in enumerate(option_texts, start=1)
        ]
        session.add(question)

        existing_slugs.add(slug)
        occupied_dates.add(publish_date)
        created += 1

    session.flush()
    return created


def seed_all(session: Session, today: date, app_env: str) -> dict[str, int]:
    if app_env == "production":
        raise SeedForbiddenError(
            "Команда seed запрещена в production: вопросы создаёт администратор."
        )

    achievements = seed_reference(session)
    categories = _seed_categories(session)
    published_at = datetime.now(timezone.utc)
    questions = _seed_questions(session, today, categories, published_at)

    return {
        "categories": len(categories),
        "achievements": len(ACHIEVEMENTS),
        "questions": questions,
        "achievements_created": achievements["achievements"],
    }
