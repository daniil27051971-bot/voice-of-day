from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.security import hash_password
from app.models import Question, User, Vote
from app.seed.runner import SeedForbiddenError


DEMO_USERS = 25


def seed_demo(
    session: Session,
    today: date,
    app_env: str,
    demo_password: str | None,
) -> dict[str, int]:
    if app_env == "production":
        raise SeedForbiddenError(
            "Команда seed-demo запрещена в production."
        )
    if not demo_password:
        raise SeedForbiddenError(
            "Для seed-demo задайте DEMO_PASSWORD."
        )

    users: list[User] = []
    created_users = 0

    for index in range(1, DEMO_USERS + 1):
        email = f"demo{index}@example.com"
        user = session.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                email=email,
                username=f"demo{index}",
                password_hash=hash_password(demo_password),
                role="user",
            )
            session.add(user)
            session.flush()
            created_users += 1
        users.append(user)

    questions = session.scalars(
        select(Question)
        .options(selectinload(Question.options))
        .where(
            Question.status == "published",
            Question.publish_date < today,
        )
        .order_by(Question.publish_date)
    ).all()

    user_ids = [user.id for user in users]
    existing = set(
        session.execute(
            select(Vote.user_id, Vote.question_id).where(
                Vote.user_id.in_(user_ids)
            )
        ).all()
    )
    created_votes = 0

    for question_index, question in enumerate(questions):
        if not question.options:
            continue

        for user_index, user in enumerate(users):
            if user_index > 0 and (question_index + user_index) % 3 == 0:
                continue
            if (user.id, question.id) in existing:
                continue

            option = question.options[
                (question_index + user_index) % len(question.options)
            ]
            session.add(
                Vote(
                    user_id=user.id,
                    question_id=question.id,
                    option_id=option.id,
                )
            )
            existing.add((user.id, question.id))
            created_votes += 1

    session.flush()

    return {
        "users": created_users,
        "votes": created_votes,
        "questions": len(questions),
    }
