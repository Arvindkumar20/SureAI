"""Authoritative local system date/time for SureAI.

Answers date, time, day, month and year questions directly from the machine's
clock instead of relying on web search or the model's training cutoff.
"""

from __future__ import annotations

import re
from datetime import datetime

DATETIME_PATTERN = re.compile(
    r"\b("
    r"today'?s?\s+date|current\s+date|date\s+today|what\s+(?:is|the)\s+date|"
    r"which\s+date|date\s+(?:kya|batao|bataiye)|"
    r"today'?s?\s+day|what\s+day\s+is\s+it|day\s+of\s+the\s+week|"
    r"current\s+month|which\s+month|what\s+month|"
    r"current\s+year|which\s+year|what\s+year|year\s+(?:kya|batao|bataiye)|"
    r"current\s+time|what\s+time\s+is\s+it|time\s+now|now\s+what\s+time|"
    r"time\s+(?:kya|batao|bataiye)|what\s+is\s+the\s+time|"
    r"system\s+(?:clock|date|time)|local\s+(?:date|time)|"
    r"aaj\s+ki\s+(?:date|tareekh|taarikh)|aaj\s+ka\s+(?:din|samay|time)|"
    r"kitni\s+tareekh|kitni\s+taarikh|kya\s+tareekh|kaun\s+si\s+tareekh|"
    r"kaun\s+sa\s+(?:din|mahina|saal|year|month)|"
    r"kitne\s+baje|kitna\s+baja|kya\s+samay|samay\s+kya|"
    r"date\s+aur\s+time|date\s+time|time\s+aur\s+date"
    r")\b|"
    r"^(?:date|time|today|samay|tareekh)\s*[?]?$",
    re.IGNORECASE,
)

OTHER_WEB_INTENT = re.compile(
    r"\b(news|weather|mausam|price|cost|rate|score|result|latest\s+version|"
    r"who\s+is|what\s+happened|search|google|forecast|election|update)\b"
    r"|taaza|khabar|search\s*karo",
    re.IGNORECASE,
)


def mentions_datetime(message: str) -> bool:
    """True when the user asks for current date, time, day, month or year."""
    return bool(DATETIME_PATTERN.search(message.strip()))


def is_datetime_only(message: str) -> bool:
    """True for pure clock questions that must not be sent to web search."""
    text = message.strip()
    return mentions_datetime(text) and not OTHER_WEB_INTENT.search(text)


def datetime_context() -> str:
    """Build a compact, unambiguous context block from the local clock."""
    now = datetime.now().astimezone()
    offset = now.strftime("%z")
    tz_offset = f"UTC{offset[:3]}:{offset[3:]}" if offset else "local time"
    tz_name = now.strftime("%Z") or tz_offset

    return (
        "Current local system date/time (authoritative — answer directly from this, "
        "do not guess or use web results):\n"
        f"- Date: {now.strftime('%Y-%m-%d')} ({now.strftime('%A, %d %B %Y')})\n"
        f"- Time: {now.strftime('%I:%M %p')} / {now.strftime('%H:%M')} "
        f"({tz_name}, {tz_offset})\n"
        f"- Year: {now.year}, Month: {now.strftime('%B')} ({now.month}), "
        f"Day of month: {now.day}, Day of week: {now.strftime('%A')}"
    )


def system_context(message: str) -> str | None:
    """Return clock context only when the message asks about date/time."""
    return datetime_context() if mentions_datetime(message) else None
