from __future__ import annotations

from collections import defaultdict
from datetime import datetime, time, timedelta
from statistics import median
from typing import Any
from zoneinfo import ZoneInfo


def parse_slot(slot: str) -> time:
    hh, mm = slot.split(":")
    return time(int(hh), int(mm))


def next_slots(
    now: datetime,
    slots: list[str],
    days: int = 7,
    taken: list[datetime] | None = None,
    min_gap_hours: float = 3,
    max_per_day: int = 3,
) -> list[datetime]:
    """Return free prime slots: future only, firm gap, daily cap respected."""
    taken = sorted(taken or [])
    out: list[datetime] = []
    per_day: dict[Any, int] = defaultdict(int)
    for t in taken:
        per_day[t.date()] += 1
    for offset in range(days):
        day = (now + timedelta(days=offset)).date()
        for slot in slots:
            cand = datetime.combine(day, parse_slot(slot), tzinfo=now.tzinfo)
            if cand <= now:
                continue
            if per_day[day] >= max_per_day:
                continue
            if any(abs((cand - t).total_seconds()) < min_gap_hours * 3600 for t in taken + out):
                continue
            out.append(cand)
            per_day[day] += 1
    return out


def assign_schedule(
    items: list[dict[str, Any]],
    now: datetime,
    slots: list[str],
    taken: list[datetime] | None = None,
    min_gap_hours: float = 3,
    max_per_day: int = 3,
) -> list[dict[str, Any]]:
    """Assign queued items to slots. Breaking items jump the queue and take the
    earliest slot; the weakest planned item shifts later (never clustered)."""
    ordered = sorted(items, key=lambda i: (not i.get("breaking", False), -float(i.get("score", 0))))
    free = next_slots(now, slots, days=14, taken=taken, min_gap_hours=min_gap_hours, max_per_day=max_per_day)
    plan = []
    for item, when in zip(ordered, free):
        plan.append({**item, "publish_at": when.isoformat(), "slot_local": when.strftime("%a %d %b %H:%M %Z")})
    return plan


def best_upload_times(videos: list[dict[str, Any]], tz: ZoneInfo, default_slots: list[str]) -> dict[str, Any]:
    """Score publish hours from the channel's own history.

    Each video contributes views/day (age-normalised) to its publish hour in
    channel timezone. Median per hour resists one viral outlier. Hours with
    fewer than 2 videos are reported but flagged low-confidence, and the
    channel's proven default slots are always returned for comparison.
    """
    by_hour: dict[int, list[float]] = defaultdict(list)
    for v in videos:
        published = v.get("published_at") or v.get("publishedAt")
        views = float(v.get("views") or v.get("viewCount") or 0)
        if not published:
            continue
        dt = datetime.fromisoformat(str(published).replace("Z", "+00:00"))
        age_days = max((datetime.now(dt.tzinfo) - dt).total_seconds() / 86400, 0.25)
        by_hour[dt.astimezone(tz).hour].append(views / age_days)
    ranked = [
        {
            "hour_ist": hour,
            "slot": f"{hour:02d}:00",
            "videos": len(vals),
            "median_views_per_day": round(median(vals), 1),
            "confidence": "ok" if len(vals) >= 3 else "low",
        }
        for hour, vals in by_hour.items()
    ]
    ranked.sort(key=lambda r: -r["median_views_per_day"])
    return {
        "ranked_hours": ranked,
        "default_slots": default_slots,
        "note": "Median views/day by publish hour from own channel; low-confidence hours need more uploads before moving a proven slot.",
    }


def cadence_warnings(publish_times: list[datetime], min_gap_hours: float = 3, max_per_day: int = 3) -> list[str]:
    warnings: list[str] = []
    times = sorted(publish_times)
    for a, b in zip(times, times[1:]):
        gap = (b - a).total_seconds() / 3600
        if gap < min_gap_hours:
            warnings.append(f"Clustered uploads {a.isoformat()} and {b.isoformat()} are {gap:.1f}h apart (< {min_gap_hours}h).")
    per_day: dict[Any, int] = defaultdict(int)
    for t in times:
        per_day[t.date()] += 1
    for day, count in per_day.items():
        if count > max_per_day:
            warnings.append(f"{day}: {count} uploads planned, cap is {max_per_day}/day.")
    return warnings
