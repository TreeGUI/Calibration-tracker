"""Streamlit page for the Calibration Tracker.

All predictions live in st.session_state["predictions"], a list of dicts.
The math is in calibration.py and the create/change rules in predictions.py;
this file only draws the page and connects buttons to those functions.
"""

from datetime import datetime, timezone

import streamlit as st

from calibration import (
    CONFIDENCE_LEVELS,
    MIN_PREDICTIONS_PER_LEVEL,
    VERDICTS,
    is_hit,
    overall_summary,
)
from display import (
    COLOR_ACCENT,
    COLOR_ON_ACCENT,
    COLOR_RIGHT,
    COLOR_VOID,
    COLOR_WRONG,
    confidence_bar_html,
    format_local_time,
    format_points,
)
from predictions import (
    CATEGORIES,
    OUTCOMES,
    create_prediction,
    remove_prediction,
    reopen_prediction,
    set_note,
    set_outcome,
)

CATEGORY_LABELS = {
    "time": "Time",
    "prompt": "Prompt",
    "answer": "Answer",
}

CATEGORY_COLORS = {
    "time": "blue",
    "prompt": "violet",
    "answer": "orange",
}

SUBJECT_EXAMPLES = {
    "time": "e.g. I'll finish the login page within 2 hours using AI",
    "prompt": "e.g. This prompt gets a working login form with no follow-up",
    "answer": "e.g. Claude's regex accepts every valid email address",
}

# Shown under the category choice so a new user knows what each one is for.
CATEGORY_GUIDES = {
    "time": {
        "question": "Will I finish in time?",
        "when": "Log it before you start a task.",
        "check": "Write it as a yes/no deadline, then check the clock.",
        "trains": "Realistic plans (AI speeds up typing, not debugging).",
    },
    "prompt": {
        "question": "Will it work on the first try?",
        "when": "Log it before you send a prompt.",
        "check": "Correct means usable with no follow-up prompt and no manual fixes.",
        "trains": "Clear prompts and tasks cut small enough.",
    },
    "answer": {
        "question": "Is the AI right?",
        "when": "Log it after the AI answers, before you use the answer.",
        "check": "Run it, test it or look it up.",
        "trains": "Knowing when to trust an answer and when to double-check.",
    },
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

OUTCOME_LABELS = {
    "correct": "Correct",
    "incorrect": "Incorrect",
    "void": "Void (can't tell)",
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
    st.session_state["new_subject"] = ""
    st.session_state["new_verdict"] = None
    st.session_state["new_confidence"] = None
    st.session_state["new_note"] = ""


def show_category_guide(category):
    """Explain the chosen category: what it asks, when to log it, how to check it."""
    guide = CATEGORY_GUIDES[category]
    st.info(
        "**" + guide["question"] + "**  \n"
        + guide["when"] + "  \n"
        + guide["check"] + "  \n"
        + "Trains: " + guide["trains"]
    )


def show_add_form():
    """Draw the form for a new prediction: stance first, then confidence."""
    st.header("New prediction")
    category = st.segmented_control(
        "Category",
        CATEGORIES,
        default=CATEGORIES[0],
        required=True,
        format_func=CATEGORY_LABELS.get,
        key="new_category",
    )
    show_category_guide(category)
    st.text_area(
        "The claim you are judging",
        placeholder=SUBJECT_EXAMPLES[category],
        key="new_subject",
    )
    verdict = st.segmented_control(
        "Is this claim correct?",
        VERDICTS,
        format_func=VERDICT_LABELS.get,
        key="new_verdict",
    )
    st.pills(
        "How sure are you?",
        CONFIDENCE_LEVELS,
        format_func=CONFIDENCE_LABELS.get,
        disabled=verdict is None,
        help="Pick your stance first. 50% is the lowest: below that, flip your stance.",
        key="new_confidence",
    )
    st.text_input("Note (optional)", key="new_note")
    st.button("Add prediction", type="primary", on_click=add_prediction_from_form)
    # pop reads the message and removes it, so it shows once, right after
    # the click, and is gone as soon as the user changes anything.
    error_message = st.session_state.pop("add_error", "")
    if error_message != "":
        st.error(error_message)


def local_time(timestamp_text):
    """Show a stored UTC timestamp in the viewer's own time zone."""
    return format_local_time(timestamp_text, st.context.timezone)


def resolve(prediction, outcome):
    """Button callback: record what really happened."""
    set_outcome(prediction, outcome, utc_now_text())


def reopen(prediction):
    """Button callback: undo a resolve, back to waiting for a result."""
    reopen_prediction(prediction)


def save_edits(prediction):
    """Button callback: save the edited note, and the outcome if it changed."""
    edit_id = prediction["id"]
    if prediction["outcome"] is not None:
        new_outcome = st.session_state["edit_outcome_" + edit_id]
        if new_outcome != prediction["outcome"]:
            set_outcome(prediction, new_outcome, utc_now_text())
    set_note(prediction, st.session_state["edit_note_" + edit_id])


def ask_to_delete(prediction_id):
    """Button callback: first click on Delete only asks for confirmation."""
    st.session_state["confirm_delete_id"] = prediction_id


def cancel_delete():
    """Button callback: forget the pending delete question."""
    st.session_state["confirm_delete_id"] = None


def delete_prediction(prediction_id):
    """Button callback: really remove the prediction."""
    st.session_state["predictions"] = remove_prediction(st.session_state["predictions"], prediction_id)
    st.session_state["confirm_delete_id"] = None


def delete_all_predictions():
    """Button callback: remove every prediction and untick the safety box."""
    st.session_state["predictions"] = []
    st.session_state["confirm_delete_all"] = False


def show_resolve_buttons(prediction):
    """Draw one button per possible outcome for a pending prediction."""
    st.write("What really happened? The claim was:")
    columns = st.columns(len(OUTCOMES))
    for number in range(len(OUTCOMES)):
        outcome = OUTCOMES[number]
        columns[number].button(
            OUTCOME_LABELS[outcome],
            key="resolve_" + outcome + "_" + prediction["id"],
            on_click=resolve,
            args=(prediction, outcome),
        )


def show_edit_section(prediction):
    """Draw the fold-out section for changing the note and the outcome.

    The subject, category, verdict and confidence are locked, so there
    are no inputs for them here.
    """
    edit_id = prediction["id"]
    with st.expander("Edit note or outcome"):
        if prediction["outcome"] is not None:
            st.radio(
                "Outcome",
                OUTCOMES,
                index=OUTCOMES.index(prediction["outcome"]),
                format_func=OUTCOME_LABELS.get,
                horizontal=True,
                key="edit_outcome_" + edit_id,
            )
        st.text_input("Note", value=prediction["note"], key="edit_note_" + edit_id)
        st.button("Save", key="save_" + edit_id, on_click=save_edits, args=(prediction,))
        if prediction["outcome"] is not None:
            st.button(
                "Back to pending",
                key="reopen_" + edit_id,
                help="Resolved it by mistake? This puts it back in the waiting list.",
                on_click=reopen,
                args=(prediction,),
            )

        if st.session_state.get("confirm_delete_id") == edit_id:
            st.warning("Delete this prediction for good?")
            left, right = st.columns(2)
            left.button("Yes, delete", key="delete_yes_" + edit_id, on_click=delete_prediction, args=(edit_id,))
            right.button("Cancel", key="delete_no_" + edit_id, on_click=cancel_delete)
        else:
            st.button("Delete", key="delete_" + edit_id, on_click=ask_to_delete, args=(edit_id,))


def badge(text, color):
    """Return Streamlit Markdown for a small colored label, e.g. :blue-badge[Time]."""
    return ":" + color + "-badge[" + text + "]"


def bar_color(prediction):
    """Pick the bar color: lime while waiting, then green / red / gray."""
    outcome = prediction["outcome"]
    if outcome is None:
        return COLOR_ACCENT
    if outcome == "void":
        return COLOR_VOID
    if is_hit(prediction):
        return COLOR_RIGHT
    return COLOR_WRONG


def outcome_badge(prediction):
    """Return the badge that sums up the result: waiting, right, wrong or void."""
    outcome = prediction["outcome"]
    if outcome is None:
        return badge(":material/hourglass_empty: Waiting", "yellow")
    if outcome == "void":
        return badge("Void · not counted", "gray")
    if is_hit(prediction):
        return badge(":material/check: You were right", "green")
    return badge(":material/close: You were wrong", "red")


def show_prediction_card(prediction):
    """Draw one prediction: the claim, colored labels, times, then controls."""
    with st.container(border=True):
        # st.text, not st.markdown: user text like a regex full of * and _
        # must show exactly as typed, not be read as formatting.
        st.text(prediction["subject"])
        category = prediction["category"]
        st.markdown(
            badge(CATEGORY_LABELS[category], CATEGORY_COLORS[category])
            + " " + badge("You said: " + VERDICT_LABELS[prediction["verdict"]], "gray")
            + " " + outcome_badge(prediction)
        )
        st.markdown(
            confidence_bar_html(
                prediction["confidence"],
                CONFIDENCE_LABELS[prediction["confidence"]],
                bar_color(prediction),
            ),
            unsafe_allow_html=True,
        )
        times = "Added " + local_time(prediction["created_at"])
        outcome = prediction["outcome"]
        if outcome is not None:
            times = times + " · Resolved " + local_time(prediction["resolved_at"])
            times = times + " as " + OUTCOME_LABELS[outcome]
        st.caption(times)
        if prediction["note"] != "":
            st.text("Note: " + prediction["note"])
        if outcome is None:
            show_resolve_buttons(prediction)
        show_edit_section(prediction)


def show_prediction_lists():
    """Draw pending predictions, then resolved ones, newest first in each."""
    pending = []
    resolved = []
    for prediction in reversed(st.session_state["predictions"]):
        if prediction["outcome"] is None:
            pending.append(prediction)
        else:
            resolved.append(prediction)

    st.header("Waiting for a result (" + str(len(pending)) + ")")
    if len(pending) == 0:
        st.write("Nothing pending.")
    for prediction in pending:
        show_prediction_card(prediction)

    st.header("Resolved (" + str(len(resolved)) + ")")
    if len(resolved) == 0:
        st.write("Nothing resolved yet.")
    for prediction in resolved:
        show_prediction_card(prediction)


def percent_text(value):
    """Turn 66.666 into "67%"."""
    return str(round(value)) + "%"


def show_header():
    """Draw the title on the left and the scoreboard numbers on the right."""
    predictions = st.session_state["predictions"]
    summary = overall_summary(predictions)

    title_column, numbers_column = st.columns([2, 3], vertical_alignment="bottom")
    title_column.title("Calibration Tracker")
    title_column.caption("Are you as right as you feel?")

    # Rates from only a few results would mislead, so wait for enough.
    enough_data = summary["count"] >= MIN_PREDICTIONS_PER_LEVEL
    if enough_data:
        hit_rate_text = percent_text(summary["hit_rate"])
        confidence_text = percent_text(summary["average_confidence"])
        score_text = format_points(summary["overconfidence"])
    else:
        hit_rate_text = "—"
        confidence_text = "—"
        score_text = "—"
    waiting_note = "Shows after " + str(MIN_PREDICTIONS_PER_LEVEL) + " calls are resolved as right or wrong."

    calls_column, hit_column, confidence_column, score_column = numbers_column.columns(4)
    calls_column.metric("Calls", len(predictions))
    hit_column.metric("Hit rate", hit_rate_text, help="How often you were right. " + waiting_note)
    confidence_column.metric("Avg confidence", confidence_text, help="How sure you said you were. " + waiting_note)
    score_column.metric(
        "Overconfident",
        score_text,
        help="Avg confidence minus hit rate. Above 0: you are more sure than you should be. " + waiting_note,
    )


def show_sidebar():
    """Draw the sidebar with the delete-everything control."""
    with st.sidebar:
        st.header("Start over")
        st.checkbox("I want to delete every prediction", key="confirm_delete_all")
        st.button(
            "Delete all predictions",
            disabled=not st.session_state["confirm_delete_all"],
            on_click=delete_all_predictions,
        )


def add_custom_styles():
    """Fix one thing the theme file cannot set: text color on the lime button.

    Streamlit draws white text on the primary button, which is hard to
    read on lime, so this one CSS rule makes it dark green instead.
    """
    st.markdown(
        '<style>[data-testid="stBaseButton-primary"] p { color: ' + COLOR_ON_ACCENT + "; }</style>",
        unsafe_allow_html=True,
    )


if "predictions" not in st.session_state:
    st.session_state["predictions"] = []

add_custom_styles()
show_sidebar()
show_header()
show_add_form()
show_prediction_lists()
