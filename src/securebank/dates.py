"""Date helpers. The bank must use the *customer's local calendar date*.

The live app derives 'today' from the UTC date (Date.toISOString), so a
customer in Asia/Dhaka (UTC+6) sees yesterday's date between 00:00 and
06:00 local time -> defect DEF-06. These helpers model the correct rule
and make 'now' injectable so tests never depend on the real clock.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

DEFAULT_TZ = "Asia/Dhaka"


class Clock:
    """Injectable clock (mocked in unit tests)."""

    def __init__(self, now: datetime | None = None, tz: str = DEFAULT_TZ):
        self._now = now
        self.tz = ZoneInfo(tz)

    def now(self) -> datetime:
        return self._now.astimezone(self.tz) if self._now else datetime.now(self.tz)

    def today(self) -> date:
        return self.now().date()


def local_date(instant: datetime, tz: str = DEFAULT_TZ) -> date:
    return instant.astimezone(ZoneInfo(tz)).date()


def utc_date(instant: datetime) -> date:
    """What the live app uses (buggy for non-UTC users)."""
    return instant.astimezone(timezone.utc).date()


def is_past(day: date, today: date) -> bool:
    return day < today


def display_date(day: date) -> str:
    """'Nov 27, 2026' - the format used in tables and confirmations."""
    return f"{day:%b} {day.day}, {day.year}"
