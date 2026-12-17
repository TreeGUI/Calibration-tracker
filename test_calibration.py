import pytest

from calibration import has_definite_outcome, is_hit


def make_prediction(confidence=70, verdict="correct", outcome=None, category="code"):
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
