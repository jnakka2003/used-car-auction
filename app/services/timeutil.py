"""UTC storage, Eastern Time display (docs/04 section 1, Time handling).

The database stores naive UTC datetimes. Everything shown to a person is
converted to America/New_York and labeled "ET". Times typed by staff in
ET are converted back to naive UTC before they're saved.
"""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

APP_TZ = ZoneInfo("America/New_York")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def to_et(utc_naive):
    """Naive UTC datetime from MySQL -> aware datetime in Eastern Time."""
    if utc_naive is None:
        return None
    return utc_naive.replace(tzinfo=timezone.utc).astimezone(APP_TZ)


def format_et(utc_naive, seconds=False, with_date=True):
    """'Dec 2, 2026 3:15 PM ET' (Windows strftime has no %-d, so build it by hand)."""
    if utc_naive is None:
        return ""
    t = to_et(utc_naive)
    hour = t.hour % 12 or 12
    clock = f"{hour}:{t.minute:02d}"
    if seconds:
        clock += f":{t.second:02d}"
    clock += " AM ET" if t.hour < 12 else " PM ET"
    if not with_date:
        return clock
    return f"{_MONTHS[t.month - 1]} {t.day}, {t.year} {clock}"


def format_date(value):
    """A DATE column (no time zone): 'Sep 1, 2026'."""
    if value is None:
        return ""
    return f"{_MONTHS[value.month - 1]} {value.day}, {value.year}"


def et_input_to_utc(local_naive):
    """A time typed in ET (e.g. from <input type="datetime-local">) -> naive UTC.

    During the November fall-back hour a local time happens twice; fold=0
    picks the first (daylight) one.
    """
    aware = local_naive.replace(tzinfo=APP_TZ, fold=0)
    return aware.astimezone(timezone.utc).replace(tzinfo=None)


def utc_to_et_input(utc_naive):
    """Naive UTC -> 'YYYY-MM-DDTHH:MM' in ET, the value format of datetime-local inputs."""
    if utc_naive is None:
        return ""
    return to_et(utc_naive).strftime("%Y-%m-%dT%H:%M")


def parse_et_input(text):
    """Parse a datetime-local value. Returns naive UTC, or None if it isn't valid."""
    try:
        local = datetime.strptime(text.strip(), "%Y-%m-%dT%H:%M")
    except (AttributeError, ValueError):
        return None
    return et_input_to_utc(local)


def today_et():
    """Today's date at the dealership (Railway's clock runs in UTC)."""
    return datetime.now(timezone.utc).astimezone(APP_TZ).date()
