from display import confidence_bar_html, format_local_time, format_points

# 02:05 UTC on Dec 17 is still the evening of Dec 16 in New York.
STORED = "2026-12-17T02:05:00+00:00"


def test_format_local_time_converts_to_the_browser_time_zone():
    # Review findings #3 and #4: show the local date, and the time of day.
    assert format_local_time(STORED, "America/New_York") == "Dec 16, 21:05 EST"


def test_format_local_time_names_the_zone_when_daylight_saving_ends():
    # Review finding: 10 minutes apart, but the clock goes back an hour.
    # Without the zone name, resolving looked earlier than creating.
    assert format_local_time("2026-11-01T05:55:00+00:00", "America/New_York") == "Nov 01, 01:55 EDT"
    assert format_local_time("2026-11-01T06:05:00+00:00", "America/New_York") == "Nov 01, 01:05 EST"


def test_format_local_time_falls_back_to_labelled_utc():
    assert format_local_time(STORED, None) == "Dec 17, 02:05 UTC"
    assert format_local_time(STORED, "Not/A_Zone") == "Dec 17, 02:05 UTC"


def test_format_points_shows_sign_and_one_decimal():
    assert format_points(12.345) == "+12.3 pts"
    assert format_points(-15) == "-15.0 pts"


def test_format_points_never_shows_minus_zero():
    # Review finding: -0.0495 used to display as "-0.0 pts".
    assert format_points(-0.0495) == "+0.0 pts"
    assert format_points(0) == "+0.0 pts"


def test_confidence_bar_fills_to_the_confidence_and_shows_the_label():
    html = confidence_bar_html(85, "Very likely (85%)", "#FAC775")
    assert "width:85%" in html
    assert "Very likely (85%)" in html
    assert "#FAC775" in html
