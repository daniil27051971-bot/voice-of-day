import argparse
import getpass
import re
import sys

from sqlalchemy import func, select

from app.core.clock import today_utc
from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import User
from app.seed.demo import seed_demo
from app.seed.runner import SeedForbiddenError, seed_all, seed_reference


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,30}$")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli",
        description="Служебные команды «Голос дня».",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser(
        "seed",
        help="Категории, достижения и 62 вопроса (только dev/test).",
    )
    subparsers.add_parser(
        "seed-reference",
        help="Только справочник достижений (безопасно в production).",
    )
    subparsers.add_parser(
        "seed-demo",
        help="25 демо-пользователей и детерминированные голоса (только dev/test).",
    )

    create_admin = subparsers.add_parser(
        "create-admin",
        help="Создать администратора (пароль вводится интерактивно).",
    )
    create_admin.add_argument("--email", required=True)
    create_admin.add_argument("--username", required=True)
    create_admin.add_argument(
        "--force",
        action="store_true",
        help="Обновить существующего пользователя и выдать ему роль admin.",
    )

    return parser


def create_admin(
    *,
    email: str,
    username: str,
    password: str,
    force: bool = False,
) -> int:
    normalized_email = email.strip().lower()
    normalized_username = username.strip()

    if not EMAIL_PATTERN.fullmatch(normalized_email):
        print("Ошибка: некорректный email.", file=sys.stderr)
        return 1
    if not USERNAME_PATTERN.fullmatch(normalized_username):
        print(
            "Ошибка: имя пользователя должно содержать 3–30 латинских символов, цифр или _.",
            file=sys.stderr,
        )
        return 1
    if len(password) < 8 or len(password) > 128:
        print("Ошибка: пароль должен быть от 8 до 128 символов.", file=sys.stderr)
        return 1

    with SessionLocal() as session:
        existing = session.scalar(
            select(User).where(
                func.lower(User.email) == normalized_email,
            )
        )
        username_owner = session.scalar(
            select(User).where(
                func.lower(User.username) == normalized_username.lower(),
            )
        )

        if username_owner is not None and (
            existing is None or username_owner.id != existing.id
        ):
            print(
                "Ошибка: имя пользователя уже занято другим аккаунтом.",
                file=sys.stderr,
            )
            return 1

        if existing is not None and not force:
            print(
                "Ошибка: пользователь с таким email уже существует. "
                "Используйте --force, чтобы обновить его.",
                file=sys.stderr,
            )
            return 1

        if existing is not None:
            existing.role = "admin"
            existing.password_hash = hash_password(password)
            session.commit()
            print(f"Пользователь {existing.email} обновлён: роль admin.")
            return 0

        user = User(
            email=normalized_email,
            username=normalized_username,
            password_hash=hash_password(password),
            role="admin",
        )
        session.add(user)
        session.commit()
        print(f"Администратор {user.email} создан.")
        return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "create-admin":
        password = getpass.getpass("Пароль: ")
        confirmation = getpass.getpass("Повторите пароль: ")

        if password != confirmation:
            print("Ошибка: пароли не совпадают.", file=sys.stderr)
            return 1

        return create_admin(
            email=args.email,
            username=args.username,
            password=password,
            force=args.force,
        )

    if args.command in {"seed", "seed-demo"} and settings.app_env == "production":
        print(
            f"Ошибка: команда {args.command} запрещена при APP_ENV=production. "
            "Используйте seed-reference или админ-панель.",
            file=sys.stderr,
        )
        return 1

    try:
        with SessionLocal() as session:
            if args.command == "seed":
                stats = seed_all(session, today_utc(), settings.app_env)
            elif args.command == "seed-demo":
                stats = seed_demo(
                    session,
                    today_utc(),
                    settings.app_env,
                    settings.demo_password,
                )
            else:
                stats = seed_reference(session)
            session.commit()
    except SeedForbiddenError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1

    print(f"Готово: {stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
