"""Turning stored values into text for the page.

Pure Python: no Streamlit here, so it can be tested on its own.
"""

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from predictions import parse_stored_time

# Colors for the parts drawn with HTML. They match .streamlit/config.toml.
COLOR_ACCENT = "#C0DD97"     # lime: waiting bar, main button
COLOR_ON_ACCENT = "#173404"  # dark green text on lime
COLOR_RIGHT = "#97C459"
COLOR_WRONG = "#F09595"
COLOR_VOID = "#878787"
COLOR_UNDER = "#85B7EB"      # underconfident score
COLOR_TRACK = "#2C2C2C"      # empty part of a bar

# Every confidence label gets the same width, so every bar track has the
# same length and 95% always looks longer than 85%. 20ch fits the longest
# label, "Almost certain (95%)": in a monospace font 1ch is one character.
BAR_LABEL_WIDTH = "20ch"

# %Z adds the zone name (EST, EDT, UTC), so the hour repeated when
# daylight saving ends still reads clearly: 01:55 EDT, then 01:05 EST.
SHORT_TIME_FORMAT = "%b %d, %H:%M %Z"


def format_local_time(timestamp_text, timezone_name):
    """Turn a stored UTC timestamp into short local text, e.g. "Dec 16, 21:05 EST".

    timezone_name is the browser's time zone, such as "America/New_York".
    If it is missing or unknown, the time stays in UTC and says "UTC".
    """
    moment = parse_stored_time(timestamp_text)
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


def confidence_bar_html(confidence, label, color):
    """Return HTML for a thin bar filled to the confidence, with its label.

    Only numbers and the app's own labels and colors go into this HTML,
    never text a user typed, so it is safe to render as HTML.
    int() makes sure the width is a plain whole number.
    """
    percent = str(int(confidence))
    return (
        '<div style="display:flex;align-items:center;gap:0.6rem;margin:0.2rem 0 0.4rem;">'
        + '<div style="flex:1;height:6px;background:' + COLOR_TRACK + ';border-radius:3px;">'
        + '<div style="width:' + percent + '%;height:6px;background:' + color + ';border-radius:3px;"></div>'
        + "</div>"
        + '<span style="font-family:monospace;font-size:0.8rem;white-space:nowrap;'
        + "flex-shrink:0;width:" + BAR_LABEL_WIDTH + ";color:" + color + ';">' + label + "</span>"
        + "</div>"
    )


def profile_score_html(points):
    """Return HTML for a category's score, e.g. "+30.0 pts over" in red.

    Red and "over" when the user is more sure than they should be,
    blue and "under" when less sure, gray and "even on average" at 0.
    Not "spot on": the score is an average, so being too sure at one
    confidence level and not sure enough at another can cancel out to 0.
    """
    text = format_points(points)
    if text.startswith("+0.0"):
        color = COLOR_VOID
        word = "even on average"
    elif points > 0:
        color = COLOR_WRONG
        word = "over"
    else:
        color = COLOR_UNDER
        word = "under"
    return (
        '<div style="font-family:monospace;font-size:1.4rem;color:' + color + ';">'
        + text + " " + word + "</div>"
    )


RESULT_WORDS = {
    "right": ("hit", COLOR_RIGHT),
    "wrong": ("miss", COLOR_WRONG),
    "void": ("void", COLOR_VOID),
}


def result_word_html(result):
    """Return HTML for a short colored word: hit (green), miss (red) or void (gray)."""
    word, color = RESULT_WORDS[result]
    return '<span style="font-family:monospace;color:' + color + ';">' + word + "</span>"
