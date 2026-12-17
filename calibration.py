"""Calibration math for the Calibration Tracker.

Pure Python: no Streamlit here, so every function can be tested on its own.

A prediction is a dict with these keys:
    id, subject, category, verdict, confidence,
    created_at, outcome, resolved_at, note

verdict  is "correct" or "incorrect": what the user believes about the claim.
outcome  is None while the prediction is pending, then becomes
         "correct" or "incorrect" (what really happened),
         or "void" when the truth can never be known.
"""

DEFINITE_OUTCOMES = ["correct", "incorrect"]


def has_definite_outcome(prediction):
    """Return True if the real result is known as correct or incorrect.

    Pending (None) and void predictions return False,
    because they say nothing about how well the user judged.
    """
    return prediction["outcome"] in DEFINITE_OUTCOMES


def is_hit(prediction):
    """Return True if the user's verdict matched what really happened.

    Only makes sense once the outcome is definite, so anything else
    is a bug in the caller and raises ValueError.
    """
    if not has_definite_outcome(prediction):
        raise ValueError("is_hit needs an outcome of 'correct' or 'incorrect'")
    return prediction["verdict"] == prediction["outcome"]
