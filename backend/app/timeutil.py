"""Time helpers. The database stores naive UTC; the shop lives in IST."""
from datetime import date, datetime, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def ist_now() -> datetime:
    return datetime.now(IST)


def today_ist() -> date:
    return ist_now().date()


def to_ist(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc).astimezone(IST)


def from_ist(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=IST)
    return dt.astimezone(timezone.utc).replace(tzinfo=None)


def iso(dt: Optional[datetime]) -> Optional[str]:
    return dt.isoformat() + "Z" if dt else None


def parse_iso(s: Optional[str]) -> Optional[datetime]:
    """Parse an ISO string (with Z / offset or naive-IST) into naive UTC."""
    if not s:
        return None
    s = s.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    return from_ist(dt) if dt.tzinfo is None else dt.astimezone(timezone.utc).replace(tzinfo=None)


def day_range(d: date):
    start = datetime(d.year, d.month, d.day, tzinfo=IST)
    return from_ist(start), from_ist(start + timedelta(days=1))
