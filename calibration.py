"""Calibration math for the Calibration Tracker.

Pure Python: no Streamlit here, so every function can be tested on its own.

A prediction is a dict with these keys:
    id, subject, category, verdict, confidence,
    created_at, outcome, resolved_at, note

verdict  is "correct" or "incorrect": what the user believes about the claim.
outcome  is None while the prediction is pending, then becomes
         "correct" or "incorrect" (what really happened),
         or "void" when the truth can never be known.

Every function here expects a list of valid predictions: confidence is
one of CONFIDENCE_LEVELS (as an int) and verdict is one of VERDICTS.
Checking that is the job of the add form and of JSON import, not of
this module. A prediction with any other confidence is left out of
every calculation.
"""

CONFIDENCE_LEVELS = [50, 60, 70, 85, 95]

# Fewer predictions than this at one confidence level is too few to trust.
MIN_PREDICTIONS_PER_LEVEL = 5

VERDICTS = ["correct", "incorrect"]

DEFINITE_OUTCOMES = ["correct", "incorrect"]


def has_definite_outcome(prediction):
    """Return True if the real result is known as correct or incorrect.

    Pending (None) and void predictions return False,
    because they say nothing about how well the user judged.
    """
    return prediction["outcome"] in DEFINITE_OUTCOMES


def is_hit(prediction):
    """Return True if the user's verdict matched what really happened.

    Only makes sense once the outcome is definite and the verdict is valid,
    so anything else is a bug in the caller and raises ValueError.
    """
    if not has_definite_outcome(prediction):
        raise ValueError("is_hit needs an outcome of 'correct' or 'incorrect'")
    if prediction["verdict"] not in VERDICTS:
        raise ValueError("is_hit needs a verdict of 'correct' or 'incorrect'")
    return prediction["verdict"] == prediction["outcome"]


def build_calibration_table(predictions):
    """Return one row per confidence level, from 50 up to 95.

    predictions must be a list: it is looped over once per level.

    Each row is a dict:
        confidence   the level, e.g. 85
        count        how many predictions at this level have a definite outcome
        hits         how many of those the user got right
        hit_rate     hits / count as a percentage (0-100), or None if count is 0
        enough_data  True if count reaches MIN_PREDICTIONS_PER_LEVEL

    Pending and void predictions are skipped.
    Perfect calibration means hit_rate equals confidence on every row.
    """
    table = []
    for level in CONFIDENCE_LEVELS:
        count = 0
        hits = 0
        for prediction in predictions:
            if prediction["confidence"] != level:
                continue
            if not has_definite_outcome(prediction):
                continue
            count = count + 1
            if is_hit(prediction):
                hits = hits + 1

        if count == 0:
            hit_rate = None
        else:
            # Multiply before dividing: 11 / 20 * 100 gives 55.00000000000001,
            # 11 * 100 / 20 gives exactly 55.0.
            hit_rate = hits * 100 / count

        row = {
            "confidence": level,
            "count": count,
            "hits": hits,
            "hit_rate": hit_rate,
            "enough_data": count >= MIN_PREDICTIONS_PER_LEVEL,
        }
        table.append(row)
    return table


def filter_by_category(predictions, category):
    """Return only the predictions whose category matches, e.g. "answer"."""
    matching = []
    for prediction in predictions:
        if prediction["category"] == category:
            matching.append(prediction)
    return matching


def overall_summary(predictions):
    """Return the headline numbers for a set of predictions, as a dict.

        count               predictions with a definite outcome
        hit_rate            how often the user was right, 0-100
        average_confidence  how sure the user said they were, 0-100
        overconfidence      average_confidence minus hit_rate

    The three rates are None when count is 0.
    Computed from the calibration table's rows, so it always counts
    exactly the same predictions as the table does.
    """
    count = 0
    hits = 0
    confidence_total = 0
    for row in build_calibration_table(predictions):
        count = count + row["count"]
        hits = hits + row["hits"]
        confidence_total = confidence_total + row["confidence"] * row["count"]

    if count == 0:
        return {"count": 0, "hit_rate": None, "average_confidence": None, "overconfidence": None}
    return {
        "count": count,
        "hit_rate": hits * 100 / count,
        "average_confidence": confidence_total / count,
        # Same as average_confidence - hit_rate, but the subtraction is
        # done on whole numbers first and divided only once, so a
        # perfectly calibrated user gets exactly 0, not -0.000000000000007.
        "overconfidence": (confidence_total - hits * 100) / count,
    }


def overconfidence_points(predictions):
    """Return average confidence minus actual hit rate, in percentage points.

    Positive: the user is overconfident (says 85%, is right 70% -> +15).
    Negative: the user is underconfident.
    Zero:     perfectly calibrated on average.
    Returns None when no prediction has a definite outcome yet.
    """
    return overall_summary(predictions)["overconfidence"]
