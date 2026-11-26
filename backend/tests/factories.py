from datetime import date, datetime, timezone

from app.models import Category, Option, Question, User, Vote


def make_user(
    session,
    *,
    email: str = "user@example.com",
    username: str = "tester",
    role: str = "user",
) -> User:
    user = User(
        email=email,
        username=username,
        password_hash="not-a-real-hash",
        role=role,
    )
    session.add(user)
    session.flush()
    return user


def make_category(
    session,
    *,
    name: str = "Тестовая категория",
    slug: str = "test-category",
) -> Category:
    category = Category(name=name, slug=slug)
    session.add(category)
    session.flush()
    return category


def make_question(
    session,
    category: Category,
    *,
    title: str = "Тестовый вопрос дня?",
    slug: str = "q-test",
    status: str = "draft",
    publish_date: date | None = None,
    options: tuple[str, ...] = ("Да", "Нет"),
) -> Question:
    question = Question(
        category_id=category.id,
        title=title,
        slug=slug,
        status=status,
        publish_date=publish_date,
        published_at=(
            datetime.now(timezone.utc) if status == "published" else None
        ),
    )
    question.options = [
        Option(text=text, position=position)
        for position, text in enumerate(options, start=1)
    ]
    session.add(question)
    session.flush()
    return question


def make_vote(session, user: User, question: Question, option: Option) -> Vote:
    vote = Vote(
        user_id=user.id,
        question_id=question.id,
        option_id=option.id,
    )
    session.add(vote)
    session.flush()
    return vote
