"""Streamlit page for the Calibration Tracker.

All predictions live in st.session_state["predictions"], a list of dicts.
The math is in calibration.py and the create/change rules in predictions.py;
this file only draws the page and connects buttons to those functions.
"""

from datetime import datetime, timezone

import streamlit as st

from calibration import CONFIDENCE_LEVELS, VERDICTS
from predictions import CATEGORIES, create_prediction

CATEGORY_LABELS = {
    "code": "Code correctness",
    "fact": "Factual accuracy",
    "time": "Time estimate",
}

SUBJECT_EXAMPLES = {
    "code": "e.g. Claude's regex accepts every valid email address",
    "fact": "e.g. ChatGPT says Python was first released in 1991",
    "time": "e.g. I'll finish the login page within 2 hours using AI",
}

VERDICT_LABELS = {
    "correct": "Correct",
    "incorrect": "Incorrect",
}

CONFIDENCE_LABELS = {
    50: "Coin flip (50%)",
    60: "Slight lean (60%)",
    70: "Probably (70%)",
    85: "Very likely (85%)",
    95: "Almost certain (95%)",
}


def utc_now_text():
    """Return the current time in UTC as text, e.g. 2026-12-17T10:00:00+00:00."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def add_prediction_from_form():
    """Button callback: build a prediction from the form, then clear the form."""
    subject = st.session_state["new_subject"]
    verdict = st.session_state["new_verdict"]
    confidence = st.session_state["new_confidence"]

    if subject.strip() == "":
        st.session_state["add_error"] = "Write what you are judging first."
        return
    if verdict is None:
        st.session_state["add_error"] = "Pick Correct or Incorrect first."
        return
    if confidence is None:
        st.session_state["add_error"] = "Pick how sure you are."
        return

    prediction = create_prediction(
        subject,
        st.session_state["new_category"],
        verdict,
        confidence,
        st.session_state["new_note"],
        utc_now_text(),
    )
    st.session_state["predictions"].append(prediction)
    st.session_state["add_error"] = ""
    st.session_state["new_subject"] = ""
    st.session_state["new_verdict"] = None
    st.session_state["new_confidence"] = None
    st.session_state["new_note"] = ""


def show_add_form():
    """Draw the form for a new prediction: stance first, then confidence."""
    st.header("New prediction")
    category = st.radio(
        "Category",
        CATEGORIES,
        format_func=CATEGORY_LABELS.get,
        horizontal=True,
        key="new_category",
    )
    st.text_area(
        "The claim you are judging",
        placeholder=SUBJECT_EXAMPLES[category],
        key="new_subject",
    )
    verdict = st.radio(
        "Is this claim correct?",
        VERDICTS,
        format_func=VERDICT_LABELS.get,
        index=None,
        horizontal=True,
        key="new_verdict",
    )
    st.radio(
        "How sure are you?",
        CONFIDENCE_LEVELS,
        format_func=CONFIDENCE_LABELS.get,
        index=None,
        horizontal=True,
        disabled=verdict is None,
        help="Pick your stance first. 50% is the lowest: below that, flip your stance.",
        key="new_confidence",
    )
    st.text_input("Note (optional)", key="new_note")
    st.button("Add prediction", type="primary", on_click=add_prediction_from_form)
    if st.session_state.get("add_error"):
        st.error(st.session_state["add_error"])


if "predictions" not in st.session_state:
    st.session_state["predictions"] = []

st.title("Calibration Tracker")
st.caption("When you say you're 85% sure about an AI's output, are you right 85% of the time?")
show_add_form()
st.write("Predictions so far:", len(st.session_state["predictions"]))
