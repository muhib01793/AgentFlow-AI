"""Date and time tool for accurate temporal grounding."""

from datetime import datetime, timezone
from langchain_core.tools import tool


@tool("current_datetime")
def datetime_tool() -> dict:
    """Return the current UTC date, time, day of week, and ISO-8601 timestamp."""
    now_utc = datetime.now(timezone.utc)
    return {
        "utc_iso": now_utc.isoformat(),
        "date": now_utc.strftime("%Y-%m-%d"),
        "time_utc": now_utc.strftime("%H:%M:%S"),
        "day_of_week": now_utc.strftime("%A"),
    }
