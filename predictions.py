"""Creating and changing predictions.

Pure Python: no Streamlit here, so every function can be tested on its own.

The lock rule lives here: once a prediction is created, nothing in this
file changes its subject, category, verdict or confidence. Only the
outcome, resolved_at and note can change later.
"""

import uuid
from datetime import datetime, timezone

from calibration import CONFIDENCE_LEVELS, VERDICTS, is_hit

# The three moments in a coding task where a person using AI makes a judgment:
# time   - before starting: will I finish in time?
# prompt - before sending a prompt: will it work on the first try?
# answer - after the AI answers: is it right?
CATEGORIES = ["time", "prompt", "answer"]

# The values an outcome can be set to. A new prediction starts at None (pending).
OUTCOMES = ["correct", "incorrect", "void"]

# What the user clicks when resolving: "was I right?" The stored outcome
# is still what the claim turned out to be; these two functions convert.
RESULTS = ["right", "wrong", "void"]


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


def reopen_prediction(prediction):
    """Put a resolved prediction back to pending, e.g. after a mis-click.

    Changes the prediction in place: outcome and resolved_at go back to None.
    """
    prediction["outcome"] = None
    prediction["resolved_at"] = None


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


def outcome_from_result(verdict, result):
    """Turn the user's answer to "was I right?" into the stored outcome.

    Right means the claim turned out the way the user said (outcome =
    verdict); wrong means the opposite. Void stays void.
    A broken verdict raises ValueError instead of becoming a real-looking
    outcome.
    """
    if verdict not in VERDICTS:
        raise ValueError("unknown verdict: " + str(verdict))
    if result == "void":
        return "void"
    if result == "right":
        return verdict
    if result == "wrong":
        if verdict == "correct":
            return "incorrect"
        return "correct"
    raise ValueError("unknown result: " + str(result))


def result_of(prediction):
    """Return "right", "wrong" or "void" for a resolved prediction."""
    if prediction["outcome"] == "void":
        return "void"
    if is_hit(prediction):
        return "right"
    return "wrong"


def parse_stored_time(timestamp_text):
    """Turn a stored timestamp into a datetime that always has a time zone.

    The app always stores UTC with "+00:00", but a timestamp typed by hand
    may have no zone at all. Python cannot compare a time with a zone to
    one without, so a time with no zone is read as UTC, like all the rest.
    """
    moment = datetime.fromisoformat(timestamp_text)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment


def resolved_time(prediction):
    """Return when the prediction was resolved, as a datetime for sorting."""
    return parse_stored_time(prediction["resolved_at"])


def sort_newest_resolved_first(resolved_predictions):
    """Return resolved predictions ordered by resolve time, latest first.

    sorted() calls resolved_time on each prediction and orders by what it
    returns. Comparing datetimes, not text, keeps the order right even if
    two timestamps are written with different time zones.
    """
    return sorted(resolved_predictions, key=resolved_time, reverse=True)
