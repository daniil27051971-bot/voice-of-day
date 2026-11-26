from datetime import date, datetime, timezone


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def today_utc() -> date:
    return now_utc().date()


def get_now() -> datetime:
    """FastAPI dependency; tests override it to travel in time."""
    return now_utc()


def get_today() -> date:
    """FastAPI dependency; tests override it instead of waiting for midnight."""
    return today_utc()
