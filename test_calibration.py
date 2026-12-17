import pytest

from calibration import (
    build_calibration_table,
    filter_by_category,
    has_definite_outcome,
    is_hit,
    overall_summary,
    overconfidence_points,
)


def make_prediction(confidence=70, verdict="correct", outcome=None, category="answer"):
    """Build a full prediction dict; tests only pass the fields they care about."""
    return {
        "id": "test-id",
        "subject": "test subject",
        "category": category,
        "verdict": verdict,
        "confidence": confidence,
        "created_at": "2026-12-16T00:00:00+00:00",
        "outcome": outcome,
        "resolved_at": None,
        "note": "",
    }


def test_has_definite_outcome_true_for_correct_and_incorrect():
    assert has_definite_outcome(make_prediction(outcome="correct")) is True
    assert has_definite_outcome(make_prediction(outcome="incorrect")) is True


def test_has_definite_outcome_false_for_pending_and_void():
    assert has_definite_outcome(make_prediction(outcome=None)) is False
    assert has_definite_outcome(make_prediction(outcome="void")) is False


def test_is_hit_when_verdict_matches_outcome():
    assert is_hit(make_prediction(verdict="correct", outcome="correct")) is True
    assert is_hit(make_prediction(verdict="incorrect", outcome="incorrect")) is True


def test_is_hit_false_when_verdict_differs_from_outcome():
    assert is_hit(make_prediction(verdict="correct", outcome="incorrect")) is False
    assert is_hit(make_prediction(verdict="incorrect", outcome="correct")) is False


def test_is_hit_rejects_pending_and_void():
    with pytest.raises(ValueError):
        is_hit(make_prediction(outcome=None))
    with pytest.raises(ValueError):
        is_hit(make_prediction(outcome="void"))


def find_row(table, confidence):
    """Return the table row for one confidence level."""
    for row in table:
        if row["confidence"] == confidence:
            return row
    raise AssertionError("no row for confidence " + str(confidence))


def test_table_has_one_row_per_level_in_order_even_when_empty():
    table = build_calibration_table([])
    levels = []
    for row in table:
        levels.append(row["confidence"])
    assert levels == [50, 60, 70, 85, 95]
    for row in table:
        assert row["count"] == 0
        assert row["hits"] == 0
        assert row["hit_rate"] is None
        assert row["enough_data"] is False


def test_table_counts_hits_and_hit_rate_per_level():
    predictions = [
        make_prediction(confidence=85, verdict="correct", outcome="correct"),
        make_prediction(confidence=85, verdict="correct", outcome="correct"),
        make_prediction(confidence=85, verdict="correct", outcome="incorrect"),
        make_prediction(confidence=85, verdict="incorrect", outcome="correct"),
        make_prediction(confidence=60, verdict="incorrect", outcome="incorrect"),
    ]
    table = build_calibration_table(predictions)

    row_85 = find_row(table, 85)
    assert row_85["count"] == 4
    assert row_85["hits"] == 2
    assert row_85["hit_rate"] == 50

    row_60 = find_row(table, 60)
    assert row_60["count"] == 1
    assert row_60["hits"] == 1
    assert row_60["hit_rate"] == 100


def test_table_skips_pending_and_void():
    predictions = [
        make_prediction(confidence=70, outcome=None),
        make_prediction(confidence=70, outcome="void"),
        make_prediction(confidence=70, verdict="correct", outcome="correct"),
    ]
    row_70 = find_row(build_calibration_table(predictions), 70)
    assert row_70["count"] == 1
    assert row_70["hits"] == 1


def test_hit_rate_is_a_percentage_not_a_fraction():
    predictions = [
        make_prediction(confidence=95, verdict="correct", outcome="correct"),
        make_prediction(confidence=95, verdict="correct", outcome="correct"),
        make_prediction(confidence=95, verdict="correct", outcome="incorrect"),
    ]
    row_95 = find_row(build_calibration_table(predictions), 95)
    assert row_95["hit_rate"] == pytest.approx(66.67, abs=0.01)


def test_enough_data_starts_at_five_predictions():
    four = []
    for _ in range(4):
        four.append(make_prediction(confidence=50, outcome="correct"))
    assert find_row(build_calibration_table(four), 50)["enough_data"] is False

    five = four + [make_prediction(confidence=50, outcome="incorrect")]
    assert find_row(build_calibration_table(five), 50)["enough_data"] is True


def test_filter_by_category_keeps_only_matching():
    answer_one = make_prediction(category="answer")
    prompt_one = make_prediction(category="prompt")
    answer_two = make_prediction(category="answer")
    result = filter_by_category([answer_one, prompt_one, answer_two], "answer")
    assert result == [answer_one, answer_two]


def test_filter_by_category_returns_empty_list_when_nothing_matches():
    assert filter_by_category([make_prediction(category="answer")], "time") == []


def test_overconfidence_is_none_without_definite_outcomes():
    assert overconfidence_points([]) is None
    pending_and_void = [make_prediction(outcome=None), make_prediction(outcome="void")]
    assert overconfidence_points(pending_and_void) is None


def test_overconfidence_positive_when_right_less_often_than_claimed():
    # Average confidence 85, right 2 out of 4 times = 50% -> +35
    predictions = [
        make_prediction(confidence=85, verdict="correct", outcome="correct"),
        make_prediction(confidence=85, verdict="correct", outcome="correct"),
        make_prediction(confidence=85, verdict="correct", outcome="incorrect"),
        make_prediction(confidence=85, verdict="correct", outcome="incorrect"),
    ]
    assert overconfidence_points(predictions) == pytest.approx(35)


def test_overconfidence_negative_when_underconfident():
    # Average confidence (50 + 70) / 2 = 60, right 2 out of 2 = 100% -> -40
    predictions = [
        make_prediction(confidence=50, verdict="correct", outcome="correct"),
        make_prediction(confidence=70, verdict="incorrect", outcome="incorrect"),
    ]
    assert overconfidence_points(predictions) == pytest.approx(-40)


def test_overconfidence_ignores_pending_and_void():
    predictions = [
        make_prediction(confidence=95, outcome=None),
        make_prediction(confidence=95, outcome="void"),
        make_prediction(confidence=60, verdict="correct", outcome="correct"),
    ]
    # Only the 60% prediction counts, and it was right -> 60 - 100 = -40
    assert overconfidence_points(predictions) == pytest.approx(-40)


def test_overconfidence_uses_the_same_predictions_as_the_table():
    # Review finding #1: a confidence outside the five levels used to be
    # skipped by the table but counted by the overconfidence score.
    predictions = [
        make_prediction(confidence=85, verdict="correct", outcome="correct"),
        make_prediction(confidence=75, verdict="correct", outcome="incorrect"),
    ]
    row_85 = find_row(build_calibration_table(predictions), 85)
    assert row_85["count"] == 1
    assert row_85["hit_rate"] == 100
    # Only the 85% prediction counts in both: 85 - 100 = -15
    assert overconfidence_points(predictions) == pytest.approx(-15)


def test_is_hit_rejects_invalid_verdict():
    # Review finding #2: a missing verdict used to count as a wrong guess.
    with pytest.raises(ValueError):
        is_hit(make_prediction(verdict=None, outcome="correct"))


def make_resolved_predictions(confidence, total, right):
    """Return `total` resolved predictions at one level, `right` of them hits."""
    predictions = []
    for number in range(total):
        if number < right:
            outcome = "correct"
        else:
            outcome = "incorrect"
        predictions.append(make_prediction(confidence=confidence, verdict="correct", outcome=outcome))
    return predictions


def test_perfect_calibration_gives_exactly_zero():
    # Review finding: float rounding used to return -7.1e-15 here,
    # which a "+.1f" format shows as "-0.0".
    predictions = make_resolved_predictions(50, 10, 5) + make_resolved_predictions(60, 10, 6)
    assert overconfidence_points(predictions) == 0


def test_whole_number_hit_rate_has_no_rounding_noise():
    # 11 out of 20 used to come out as 55.00000000000001
    row_70 = find_row(build_calibration_table(make_resolved_predictions(70, 20, 11)), 70)
    assert row_70["hit_rate"] == 55


def test_overconfidence_weights_each_level_by_its_count():
    # Review finding: guards against switching to a plain average of levels.
    # Two at 85% (both right) + one at 50% (wrong):
    # weighted average confidence = (85 + 85 + 50) / 3 = 73.33
    # hit rate = 2 / 3 = 66.67  ->  +6.67
    # A plain average of the levels, (85 + 50) / 2 = 67.5, would give +0.83.
    predictions = make_resolved_predictions(85, 2, 2) + make_resolved_predictions(50, 1, 0)
    assert overconfidence_points(predictions) == pytest.approx(6.67, abs=0.01)


def test_overall_summary_is_empty_without_definite_outcomes():
    summary = overall_summary([make_prediction(outcome=None)])
    assert summary == {"count": 0, "hit_rate": None, "average_confidence": None, "overconfidence": None}


def test_overall_summary_gives_count_rates_and_overconfidence():
    # Two at 85% (both right) + one at 50% (wrong)
    predictions = make_resolved_predictions(85, 2, 2) + make_resolved_predictions(50, 1, 0)
    summary = overall_summary(predictions)
    assert summary["count"] == 3
    assert summary["hit_rate"] == pytest.approx(66.67, abs=0.01)
    assert summary["average_confidence"] == pytest.approx(73.33, abs=0.01)
    assert summary["overconfidence"] == pytest.approx(6.67, abs=0.01)
