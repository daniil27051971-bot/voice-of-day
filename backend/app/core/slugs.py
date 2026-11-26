import re
import secrets

from app.core.errors import AppError


SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
RESERVED_SLUGS = {"today"}


def generate_slug() -> str:
    return f"q-{secrets.token_hex(4)}"


def validate_slug(slug: str) -> str:
    if slug in RESERVED_SLUGS:
        raise AppError(
            "reserved_slug",
            "Этот slug зарезервирован",
            status_code=422,
            details=[{"field": "slug", "message": "Slug 'today' зарезервирован"}],
        )

    if not 3 <= len(slug) <= 80 or not SLUG_PATTERN.fullmatch(slug):
        raise AppError(
            "validation_error",
            "Некорректный slug",
            status_code=422,
            details=[
                {
                    "field": "slug",
                    "message": "Используйте 3–80 символов: латиница, цифры и дефисы",
                }
            ],
        )

    return slug
