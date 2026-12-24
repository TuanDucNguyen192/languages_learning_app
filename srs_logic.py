"""Thuat toan SM-2 rut gọn — port tu server/srs.js."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

MIN_EASE = 1.3


def _iso(dt: datetime) -> datetime:
    return dt.replace(microsecond=0)


def schedule(card: dict, grade: int) -> dict:
    """Tra ve trang thai moi cua the sau khi cham grade (0|3|4|5)."""
    ease = float(card.get("ease") or 2.5)
    interval = int(card.get("interval") or 0)
    repetitions = int(card.get("repetitions") or 0)
    lapses = int(card.get("lapses") or 0)
    now = datetime.now(timezone.utc)

    if grade <= 2:
        return {
            "ease": round(max(MIN_EASE, ease - 0.2), 2),
            "interval": 0,
            "repetitions": 0,
            "lapses": lapses + 1,
            "due_at": _iso(now + timedelta(minutes=10)),
            "state": "relearning",
        }

    ease = ease + (0.1 - (5 - grade) * (0.08 + (5 - grade) * 0.02))
    ease = max(MIN_EASE, ease)
    repetitions += 1

    if repetitions == 1:
        interval = 3 if grade == 5 else 1
    elif repetitions == 2:
        interval = 6 if grade == 5 else 4
    else:
        factor = 1.2 if grade == 3 else (ease * 1.3 if grade == 5 else ease)
        interval = round(max(1, interval) * factor)
    interval = min(interval, 365)

    return {
        "ease": round(ease, 2),
        "interval": interval,
        "repetitions": repetitions,
        "lapses": lapses,
        "due_at": _iso(now + timedelta(days=interval)),
        "state": "review",
    }
