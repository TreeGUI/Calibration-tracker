from display import (
    COLOR_UNDER,
    COLOR_VOID,
    COLOR_WRONG,
    confidence_bar_html,
    format_local_time,
    format_points,
    profile_score_html,
    result_word_html,
)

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


def test_profile_score_says_over_under_or_even_on_average():
    over = profile_score_html(30)
    assert "+30.0 pts over" in over and COLOR_WRONG in over
    under = profile_score_html(-8)
    assert "-8.0 pts under" in under and COLOR_UNDER in under
    # Zero is only an average: it must not claim perfect calibration.
    even = profile_score_html(-0.04)
    assert "+0.0 pts even on average" in even and COLOR_VOID in even
    assert "spot on" not in even


def test_result_word_names_and_colors_each_result():
    assert ">hit<" in result_word_html("right")
    assert ">miss<" in result_word_html("wrong")
    assert ">void<" in result_word_html("void")


def test_confidence_bar_labels_all_get_the_same_width():
    # Equal label width means equal track length for every bar.
    short_label_bar = confidence_bar_html(50, "Coin flip (50%)", "#C0DD97")
    long_label_bar = confidence_bar_html(95, "Almost certain (95%)", "#C0DD97")
    assert "width:20ch" in short_label_bar
    assert "width:20ch" in long_label_bar


def test_format_local_time_reads_a_time_without_zone_as_utc():
    assert format_local_time("2026-12-17T02:05:00", "America/New_York") == "Dec 16, 21:05 EST"
