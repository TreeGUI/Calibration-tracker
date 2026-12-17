import pytest

from predictions import create_prediction

TIME = "2026-12-17T10:00:00+00:00"


def test_create_prediction_fills_every_field():
    prediction = create_prediction("  AI says the regex works  ", "code", "correct", 85, " my note ", TIME)
    assert prediction["subject"] == "AI says the regex works"
    assert prediction["category"] == "code"
    assert prediction["verdict"] == "correct"
    assert prediction["confidence"] == 85
    assert prediction["created_at"] == TIME
    assert prediction["outcome"] is None
    assert prediction["resolved_at"] is None
    assert prediction["note"] == "my note"
    assert len(prediction["id"]) == 36


def test_create_prediction_gives_each_prediction_a_different_id():
    first = create_prediction("a", "code", "correct", 50, "", TIME)
    second = create_prediction("a", "code", "correct", 50, "", TIME)
    assert first["id"] != second["id"]


def test_create_prediction_rejects_empty_subject():
    with pytest.raises(ValueError):
        create_prediction("   ", "code", "correct", 50, "", TIME)


def test_create_prediction_rejects_values_outside_the_allowed_lists():
    with pytest.raises(ValueError):
        create_prediction("a", "music", "correct", 50, "", TIME)
    with pytest.raises(ValueError):
        create_prediction("a", "code", None, 50, "", TIME)
    with pytest.raises(ValueError):
        create_prediction("a", "code", "correct", 75, "", TIME)
    with pytest.raises(ValueError):
        create_prediction("a", "code", "correct", "85", "", TIME)
