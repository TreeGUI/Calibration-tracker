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
    filter_by_category,
    overall_summary,
)
from display import (
    COLOR_ACCENT,
    COLOR_ON_ACCENT,
    confidence_bar_html,
    format_local_time,
    format_points,
    profile_score_html,
    result_word_html,
)
from predictions import (
    CATEGORIES,
    RESULTS,
    create_prediction,
    outcome_from_result,
    remove_prediction,
    reopen_prediction,
    result_of,
    set_note,
    set_outcome,
    sort_newest_resolved_first,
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
    "correct": "Yes",
    "incorrect": "No",
}

CONFIDENCE_LABELS = {
    50: "Coin flip (50%)",
    60: "Slight lean (60%)",
    70: "Probably (70%)",
    85: "Very likely (85%)",
    95: "Almost certain (95%)",
}

RESULT_LABELS = {
    "right": "Right",
    "wrong": "Wrong",
    "void": "Can't tell",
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
        st.session_state["add_error"] = "Pick Yes or No first."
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


def clear_confidence():
    """Stance callback: a confidence belongs to one stance, so clear it.

    Without this, switching from Yes at 95% to No kept 95% selected,
    and the user could save a confidence they never chose for No.
    """
    st.session_state["new_confidence"] = None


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
    st.subheader("1 · Make a call")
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
        "Do you think it's true?",
        VERDICTS,
        format_func=VERDICT_LABELS.get,
        on_change=clear_confidence,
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
    st.button("Log call", type="primary", on_click=add_prediction_from_form)
    # pop reads the message and removes it, so it shows once, right after
    # the click, and is gone as soon as the user changes anything.
    error_message = st.session_state.pop("add_error", "")
    if error_message != "":
        st.error(error_message)


def local_time(timestamp_text):
    """Show a stored UTC timestamp in the viewer's own time zone."""
    return format_local_time(timestamp_text, st.context.timezone)


def resolve_with_result(prediction, result):
    """Button callback: the user says whether they were right."""
    outcome = outcome_from_result(prediction["verdict"], result)
    set_outcome(prediction, outcome, utc_now_text())


def reopen(prediction):
    """Button callback: undo a resolve, back to waiting for a result."""
    reopen_prediction(prediction)


def save_edits(prediction):
    """Button callback: save the edited note, and the result if it changed."""
    edit_id = prediction["id"]
    if prediction["outcome"] is not None:
        new_result = st.session_state["edit_result_" + edit_id]
        if new_result != result_of(prediction):
            outcome = outcome_from_result(prediction["verdict"], new_result)
            set_outcome(prediction, outcome, utc_now_text())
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
    """Draw the one-click buttons that resolve an open call.

    The buttons say "I was" so they clearly judge the user's own call.
    A plain "Wrong" was easy to click for "the AI was wrong", which on
    an Answer call where the user said No records the opposite result.
    """
    st.caption("Did your call turn out right?")
    right_column, wrong_column, void_column, menu_column = st.columns(4)
    right_column.button(
        ":material/check: I was right",
        key="right_" + prediction["id"],
        on_click=resolve_with_result,
        args=(prediction, "right"),
    )
    wrong_column.button(
        ":material/close: I was wrong",
        key="wrong_" + prediction["id"],
        on_click=resolve_with_result,
        args=(prediction, "wrong"),
    )
    void_column.button(
        "Can't tell",
        key="void_" + prediction["id"],
        help="You'll never know for sure: not counted in your stats.",
        on_click=resolve_with_result,
        args=(prediction, "void"),
    )
    with menu_column:
        show_edit_menu(prediction)


def show_edit_menu(prediction):
    """Draw a small pop-up menu for the note, the result and deleting.

    The subject, category, verdict and confidence are locked, so there
    are no inputs for them here.
    """
    edit_id = prediction["id"]
    with st.popover(":material/more_horiz:"):
        if prediction["outcome"] is not None:
            st.segmented_control(
                "Were you right?",
                RESULTS,
                default=result_of(prediction),
                required=True,
                format_func=RESULT_LABELS.get,
                key="edit_result_" + edit_id,
            )
        st.text_input("Note", value=prediction["note"], key="edit_note_" + edit_id)
        st.button("Save", key="save_" + edit_id, on_click=save_edits, args=(prediction,))
        if prediction["outcome"] is not None:
            st.button(
                "Back to open calls",
                key="reopen_" + edit_id,
                help="Resolved it by mistake? This puts it back in the open list.",
                on_click=reopen,
                args=(prediction,),
            )

        if st.session_state.get("confirm_delete_id") == edit_id:
            st.warning("Delete this call for good?")
            left, right = st.columns(2)
            left.button("Yes, delete", key="delete_yes_" + edit_id, on_click=delete_prediction, args=(edit_id,))
            right.button("Cancel", key="delete_no_" + edit_id, on_click=cancel_delete)
        else:
            st.button("Delete", key="delete_" + edit_id, on_click=ask_to_delete, args=(edit_id,))


def badge(text, color):
    """Return Streamlit Markdown for a small colored label, e.g. :blue-badge[Time]."""
    return ":" + color + "-badge[" + text + "]"


def show_open_call(prediction):
    """Draw one open call: the claim, labels, confidence bar, time, buttons."""
    with st.container(border=True):
        # st.text, not st.markdown: user text like a regex full of * and _
        # must show exactly as typed, not be read as formatting.
        st.text(prediction["subject"])
        category = prediction["category"]
        st.markdown(
            badge(CATEGORY_LABELS[category], CATEGORY_COLORS[category])
            + " " + badge("You said: " + VERDICT_LABELS[prediction["verdict"]], "gray")
        )
        st.markdown(
            confidence_bar_html(
                prediction["confidence"],
                CONFIDENCE_LABELS[prediction["confidence"]],
                COLOR_ACCENT,
            ),
            unsafe_allow_html=True,
        )
        st.caption("Logged " + local_time(prediction["created_at"]))
        if prediction["note"] != "":
            st.text("Note: " + prediction["note"])
        show_resolve_buttons(prediction)


def split_open_and_resolved():
    """Return (open calls, resolved calls).

    Open calls: newest logged first. Resolved calls: newest resolved
    first, to match the resolve time each track record row shows.
    """
    open_calls = []
    resolved_calls = []
    for prediction in reversed(st.session_state["predictions"]):
        if prediction["outcome"] is None:
            open_calls.append(prediction)
        else:
            resolved_calls.append(prediction)
    return open_calls, sort_newest_resolved_first(resolved_calls)


def show_open_calls(open_calls):
    """Draw the calls still waiting for a result."""
    st.subheader("2 · Open calls (" + str(len(open_calls)) + ")")
    if len(open_calls) == 0:
        st.caption("No open calls. Log one, then come back when you know the result.")
    for prediction in open_calls:
        show_open_call(prediction)


def show_track_record(resolved_calls):
    """Draw resolved calls as compact rows: result, claim, details, menu."""
    st.subheader("4 · Track record (" + str(len(resolved_calls)) + ")")
    if len(resolved_calls) == 0:
        st.caption("Resolved calls show up here.")
    for prediction in resolved_calls:
        with st.container(border=True):
            result_column, claim_column, details_column, menu_column = st.columns(
                [1, 7, 3, 1], vertical_alignment="center"
            )
            result_column.markdown(result_word_html(result_of(prediction)), unsafe_allow_html=True)
            claim_column.text(prediction["subject"])
            if prediction["note"] != "":
                claim_column.text("Note: " + prediction["note"])
            details_column.caption(
                CATEGORY_LABELS[prediction["category"]]
                + " · said " + VERDICT_LABELS[prediction["verdict"]]
                + " · " + str(prediction["confidence"]) + "%"
                + " · " + local_time(prediction["resolved_at"])
            )
            with menu_column:
                show_edit_menu(prediction)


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


def show_profile():
    """Draw one card per category: how sure the user was versus how right."""
    st.subheader("3 · Your judgment profile")
    columns = st.columns(len(CATEGORIES))
    for number in range(len(CATEGORIES)):
        category = CATEGORIES[number]
        summary = overall_summary(filter_by_category(st.session_state["predictions"], category))
        with columns[number].container(border=True):
            st.markdown(badge(CATEGORY_LABELS[category], CATEGORY_COLORS[category]))
            st.caption(CATEGORY_GUIDES[category]["question"])
            if summary["count"] < MIN_PREDICTIONS_PER_LEVEL:
                st.write("Not enough calls yet (" + str(summary["count"]) + "/" + str(MIN_PREDICTIONS_PER_LEVEL) + ")")
            else:
                st.caption(
                    "said " + percent_text(summary["average_confidence"])
                    + " · right " + percent_text(summary["hit_rate"])
                )
                st.markdown(profile_score_html(summary["overconfidence"]), unsafe_allow_html=True)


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
    """Fix two things the theme file cannot set, with one CSS rule each.

    1. Streamlit draws white text on the primary button, which is hard
       to read on lime, so the text is made dark green instead.
    2. A row of chips scrolls sideways when it is too long, which hid
       "Almost certain (95%)" in a half-width column; wrap it instead.
    """
    st.markdown(
        "<style>"
        + '[data-testid="stBaseButton-primary"] p { color: ' + COLOR_ON_ACCENT + "; }"
        + '[data-testid="stButtonGroup"] > div { flex-wrap: wrap; }'
        + "</style>",
        unsafe_allow_html=True,
    )


# Wide layout: the two columns and the scoreboard need the room.
# The sidebar only holds "Start over", which is rarely used, so it starts closed.
st.set_page_config(page_title="Calibration Tracker", layout="wide", initial_sidebar_state="collapsed")

if "predictions" not in st.session_state:
    st.session_state["predictions"] = []

add_custom_styles()
show_sidebar()
show_header()
open_calls, resolved_calls = split_open_and_resolved()
compose_column, open_calls_column = st.columns([1, 1.2], gap="large")
with compose_column:
    show_add_form()
with open_calls_column:
    show_open_calls(open_calls)
show_profile()
show_track_record(resolved_calls)
