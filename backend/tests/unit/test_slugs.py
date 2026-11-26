import re

import pytest

from app.core.errors import AppError
from app.core.slugs import generate_slug, validate_slug


SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def test_generated_slug_format_and_uniqueness():
    slugs = {generate_slug() for _ in range(100)}

    assert len(slugs) == 100
    assert all(SLUG_PATTERN.fullmatch(slug) for slug in slugs)
    assert all(len(slug) == 10 for slug in slugs)


def test_valid_slugs_are_accepted():
    for slug in ("seed-2030-01-01", "q-a1b2c3d4", "abc"):
        assert validate_slug(slug) == slug


def test_reserved_slug_is_rejected():
    with pytest.raises(AppError) as error:
        validate_slug("today")

    assert error.value.code == "reserved_slug"
    assert error.value.status_code == 422


def test_invalid_slugs_are_rejected():
    for slug in ("", "A", "Bad-Slug", "with space", "ab", "-start", "end-"):
        with pytest.raises(AppError) as error:
            validate_slug(slug)

        assert error.value.code == "validation_error"
        assert error.value.status_code == 422
