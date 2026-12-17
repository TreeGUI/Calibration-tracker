import pytest

from predictions import (
    create_prediction,
    parse_stored_time,
    outcome_from_result,
    remove_prediction,
    result_of,
    reopen_prediction,
    set_note,
    set_outcome,
    sort_newest_resolved_first,
)

TIME = "2026-12-17T10:00:00+00:00"


def test_create_prediction_fills_every_field():
    prediction = create_prediction("  AI says the regex works  ", "answer", "correct", 85, " my note ", TIME)
    assert prediction["subject"] == "AI says the regex works"
    assert prediction["category"] == "answer"
    assert prediction["verdict"] == "correct"
    assert prediction["confidence"] == 85
    assert prediction["created_at"] == TIME
    assert prediction["outcome"] is None
    assert prediction["resolved_at"] is None
    assert prediction["note"] == "my note"
    assert len(prediction["id"]) == 36


def test_create_prediction_gives_each_prediction_a_different_id():
    first = create_prediction("a", "answer", "correct", 50, "", TIME)
    second = create_prediction("a", "answer", "correct", 50, "", TIME)
    assert first["id"] != second["id"]


def test_create_prediction_rejects_empty_subject():
    with pytest.raises(ValueError):
        create_prediction("   ", "answer", "correct", 50, "", TIME)


def test_create_prediction_rejects_values_outside_the_allowed_lists():
    with pytest.raises(ValueError):
        create_prediction("a", "music", "correct", 50, "", TIME)
    with pytest.raises(ValueError):
        create_prediction("a", "answer", None, 50, "", TIME)
    with pytest.raises(ValueError):
        create_prediction("a", "answer", "correct", 75, "", TIME)
    with pytest.raises(ValueError):
        create_prediction("a", "answer", "correct", "85", "", TIME)


LATER = "2026-12-18T09:30:00+00:00"


def test_set_outcome_records_result_and_time():
    prediction = create_prediction("a", "prompt", "incorrect", 70, "", TIME)
    set_outcome(prediction, "incorrect", LATER)
    assert prediction["outcome"] == "incorrect"
    assert prediction["resolved_at"] == LATER


def test_set_outcome_can_correct_an_earlier_outcome():
    prediction = create_prediction("a", "prompt", "incorrect", 70, "", TIME)
    set_outcome(prediction, "correct", TIME)
    set_outcome(prediction, "void", LATER)
    assert prediction["outcome"] == "void"
    assert prediction["resolved_at"] == LATER


def test_set_outcome_rejects_unknown_outcome_and_pending():
    prediction = create_prediction("a", "prompt", "incorrect", 70, "", TIME)
    with pytest.raises(ValueError):
        set_outcome(prediction, "maybe", LATER)
    with pytest.raises(ValueError):
        set_outcome(prediction, None, LATER)


def test_reopen_prediction_makes_it_pending_again():
    prediction = create_prediction("a", "answer", "correct", 85, "", TIME)
    set_outcome(prediction, "correct", LATER)
    reopen_prediction(prediction)
    assert prediction["outcome"] is None
    assert prediction["resolved_at"] is None
    assert prediction["verdict"] == "correct"
    assert prediction["confidence"] == 85


def test_set_outcome_and_set_note_leave_locked_fields_alone():
    prediction = create_prediction("subject", "time", "correct", 95, "", TIME)
    set_outcome(prediction, "incorrect", LATER)
    set_note(prediction, "  took 3 hours  ")
    assert prediction["note"] == "took 3 hours"
    assert prediction["subject"] == "subject"
    assert prediction["category"] == "time"
    assert prediction["verdict"] == "correct"
    assert prediction["confidence"] == 95
    assert prediction["created_at"] == TIME


def test_remove_prediction_drops_only_the_matching_id():
    first = create_prediction("first", "answer", "correct", 50, "", TIME)
    second = create_prediction("second", "answer", "correct", 50, "", TIME)
    remaining = remove_prediction([first, second], first["id"])
    assert remaining == [second]


def test_remove_prediction_with_unknown_id_keeps_everything():
    first = create_prediction("first", "answer", "correct", 50, "", TIME)
    assert remove_prediction([first], "no-such-id") == [first]


def test_outcome_from_result_right_keeps_the_verdict():
    assert outcome_from_result("correct", "right") == "correct"
    assert outcome_from_result("incorrect", "right") == "incorrect"


def test_outcome_from_result_wrong_flips_the_verdict():
    assert outcome_from_result("correct", "wrong") == "incorrect"
    assert outcome_from_result("incorrect", "wrong") == "correct"


def test_outcome_from_result_rejects_a_broken_verdict():
    for broken_verdict in [None, "maybe"]:
        with pytest.raises(ValueError):
            outcome_from_result(broken_verdict, "wrong")


def test_outcome_from_result_void_and_unknown():
    assert outcome_from_result("correct", "void") == "void"
    with pytest.raises(ValueError):
        outcome_from_result("correct", "maybe")


def test_result_of_reverses_outcome_from_result():
    for verdict in ["correct", "incorrect"]:
        for result in ["right", "wrong", "void"]:
            prediction = create_prediction("a", "time", verdict, 70, "", TIME)
            set_outcome(prediction, outcome_from_result(verdict, result), LATER)
            assert result_of(prediction) == result


def test_sort_newest_resolved_first_orders_by_resolve_time_not_creation():
    created_first = create_prediction("A", "time", "correct", 70, "", TIME)
    created_second = create_prediction("B", "time", "correct", 70, "", TIME)
    set_outcome(created_second, "correct", "2026-12-18T14:00:00+00:00")
    set_outcome(created_first, "correct", "2026-12-18T15:00:00+00:00")
    in_order = sort_newest_resolved_first([created_second, created_first])
    assert in_order == [created_first, created_second]


def test_sort_newest_resolved_first_compares_times_across_zones():
    # 10:00 in New York (EST) is 15:00 UTC, so it is later than 14:00 UTC.
    new_york = create_prediction("NY", "time", "correct", 70, "", TIME)
    utc = create_prediction("UTC", "time", "correct", 70, "", TIME)
    set_outcome(new_york, "correct", "2026-12-18T10:00:00-05:00")
    set_outcome(utc, "correct", "2026-12-18T14:00:00+00:00")
    assert sort_newest_resolved_first([utc, new_york]) == [new_york, utc]


def test_parse_stored_time_reads_a_time_without_zone_as_utc():
    assert parse_stored_time("2026-12-17T03:00:00") == parse_stored_time("2026-12-17T03:00:00+00:00")


def test_sort_newest_resolved_first_handles_a_time_without_zone():
    # Before the fix this raised TypeError: can't compare offset-naive
    # and offset-aware datetimes, and the whole page stopped drawing.
    no_zone = create_prediction("no zone", "time", "correct", 70, "", TIME)
    with_zone = create_prediction("with zone", "time", "correct", 70, "", TIME)
    set_outcome(no_zone, "correct", "2026-12-17T03:00:00")
    set_outcome(with_zone, "correct", "2026-12-17T02:00:00+00:00")
    assert sort_newest_resolved_first([with_zone, no_zone]) == [no_zone, with_zone]
