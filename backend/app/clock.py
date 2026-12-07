from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.config import get_settings


def get_today() -> date:
    """Business 'today' (SPEC §5.4). A FastAPI dependency so tests can pin the date."""
    return datetime.now(ZoneInfo(get_settings().timezone)).date()
