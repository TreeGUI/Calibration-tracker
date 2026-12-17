"""Creating and changing predictions.

Pure Python: no Streamlit here, so every function can be tested on its own.

The lock rule lives here: once a prediction is created, nothing in this
file changes its subject, category, verdict or confidence. Only the
outcome, resolved_at and note can change later.
"""

import uuid

from calibration import CONFIDENCE_LEVELS, VERDICTS

CATEGORIES = ["code", "fact", "time"]

# The values an outcome can be set to. A new prediction starts at None (pending).
OUTCOMES = ["correct", "incorrect", "void"]


def create_prediction(subject, category, verdict, confidence, note, created_at):
    """Return a new pending prediction dict with a fresh random id.

    created_at is passed in (as text) instead of read from the clock,
    so tests can use a fixed time.
    Raises ValueError if any field is not one of the allowed values.
    """
    subject = subject.strip()
    if subject == "":
        raise ValueError("subject must not be empty")
    if category not in CATEGORIES:
        raise ValueError("unknown category: " + str(category))
    if verdict not in VERDICTS:
        raise ValueError("unknown verdict: " + str(verdict))
    if confidence not in CONFIDENCE_LEVELS:
        raise ValueError("unknown confidence: " + str(confidence))

    return {
        "id": str(uuid.uuid4()),
        "subject": subject,
        "category": category,
        "verdict": verdict,
        "confidence": confidence,
        "created_at": created_at,
        "outcome": None,
        "resolved_at": None,
        "note": note.strip(),
    }


def set_outcome(prediction, outcome, resolved_at):
    """Record what really happened, or correct an earlier outcome.

    Changes the prediction in place. resolved_at is updated every time,
    so it always says when the current outcome was recorded.
    """
    if outcome not in OUTCOMES:
        raise ValueError("unknown outcome: " + str(outcome))
    prediction["outcome"] = outcome
    prediction["resolved_at"] = resolved_at


def set_note(prediction, note):
    """Replace the prediction's note. Changes the prediction in place."""
    prediction["note"] = note.strip()


def remove_prediction(predictions, prediction_id):
    """Return a new list without the prediction that has this id."""
    kept = []
    for prediction in predictions:
        if prediction["id"] != prediction_id:
            kept.append(prediction)
    return kept
