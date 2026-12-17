from display import format_local_time

# 02:05 UTC on Dec 17 is still the evening of Dec 16 in New York.
STORED = "2026-12-17T02:05:00+00:00"


def test_format_local_time_converts_to_the_browser_time_zone():
    # Review findings #3 and #4: show the local date, and the time of day.
    assert format_local_time(STORED, "America/New_York") == "Dec 16, 21:05"


def test_format_local_time_falls_back_to_labelled_utc():
    assert format_local_time(STORED, None) == "Dec 17, 02:05 UTC"
    assert format_local_time(STORED, "Not/A_Zone") == "Dec 17, 02:05 UTC"
