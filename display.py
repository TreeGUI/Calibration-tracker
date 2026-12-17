"""Turning stored values into text for the page.

Pure Python: no Streamlit here, so it can be tested on its own.
"""

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

# %Z adds the zone name (EST, EDT, UTC), so the hour repeated when
# daylight saving ends still reads clearly: 01:55 EDT, then 01:05 EST.
SHORT_TIME_FORMAT = "%b %d, %H:%M %Z"


def format_local_time(timestamp_text, timezone_name):
    """Turn a stored UTC timestamp into short local text, e.g. "Dec 16, 21:05 EST".

    timezone_name is the browser's time zone, such as "America/New_York".
    If it is missing or unknown, the time stays in UTC and says "UTC".
    """
    moment = datetime.fromisoformat(timestamp_text)
    if timezone_name is None:
        return moment.strftime(SHORT_TIME_FORMAT)
    try:
        zone = ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError):
        return moment.strftime(SHORT_TIME_FORMAT)
    return moment.astimezone(zone).strftime(SHORT_TIME_FORMAT)


def format_points(points):
    """Turn an overconfidence score into text like "+12.5 pts".

    Rounds to one decimal first, so a tiny negative such as -0.04
    shows as "+0.0 pts" instead of a confusing "-0.0 pts".
    """
    rounded = round(points, 1)
    if rounded == 0:
        rounded = 0.0
    return f"{rounded:+.1f} pts"
