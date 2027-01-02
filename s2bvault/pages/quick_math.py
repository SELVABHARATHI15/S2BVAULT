"""Arithmetic-speed drill page."""

import reflex as rx

from s2bvault.components.layout import (
    ACCENT_TEXT,
    BORDER,
    BORDER_STRONG,
    CARD_BG,
    MUTED,
    TEXT,
    action_button,
    app_shell,
    empty_panel,
    ui_card,
)
from s2bvault.state.auth import LoginState
from s2bvault.state.quick_math import QuickMathState
from s2bvault.state.theme import ThemeState


def mistake_row(mistake: rx.Var) -> rx.Component:
    return rx.hstack(
        rx.text(mistake.prompt, font_size="12px", color=TEXT, flex="1"),
        rx.text("Your answer: " + mistake.submitted, font_size="11px", color="#dc2626"),
        rx.text("Correct: " + mistake.expected, font_size="11px", color="#16803c"),
        width="100%",
        wrap="wrap",
        padding="8px 10px",
        border=BORDER,
        border_radius="8px",
        background=CARD_BG,
    )


def session_panel() -> rx.Component:
    return ui_card(
        rx.hstack(
            rx.vstack(
                rx.text(
                    QuickMathState.current_question.prompt,
                    font_size="30px",
                    font_weight="600",
                    color=TEXT,
                    margin_bottom="2px",
                ),
                rx.text(
                    f"Question {QuickMathState.current_index + 1} of {QuickMathState.questions.length()}",
                    font_size="12px",
                    color=MUTED,
                ),
                spacing="0",
                align="start",
                flex="1",
            ),
            rx.vstack(
                rx.text("Score", font_size="10px", color=MUTED),
                rx.text(
                    QuickMathState.score,
                    " / ",
                    QuickMathState.answered_count,
                    font_size="17px",
                    font_weight="600",
                    color=TEXT,
                ),
                spacing="0",
                align="end",
            ),
            width="100%",
            align="start",
            margin_bottom="14px",
        ),
        rx.hstack(
            rx.input(
                placeholder="Type answer, then press Enter",
                value=QuickMathState.answer_input,
                on_change=QuickMathState.set_answer_input,
                on_key_down=QuickMathState.handle_answer_key,
                type="number",
                step="any",
                size="3",
                flex="1",
                disabled=QuickMathState.current_answer.submitted != "",
                border=BORDER_STRONG,
                border_radius="8px",
                background=CARD_BG,
                color=TEXT,
            ),
            action_button(
                "Submit",
                "corner-down-left",
                primary=True,
                on_click=QuickMathState.submit_answer,
            ),
            spacing="2",
            width="100%",
        ),
        rx.cond(
            QuickMathState.current_answer.submitted != "",
            rx.vstack(
                rx.text(
                    QuickMathState.result_message,
                    font_size="13px",
                    font_weight="500",
                    color=rx.cond(QuickMathState.was_correct, "#16803c", "#dc2626"),
                    margin_top="10px",
                ),
                rx.cond(
                    QuickMathState.was_correct == False,
                    rx.text(
                        "Correct answer: " + QuickMathState.current_question.expected_answer,
                        font_size="12px",
                        color=MUTED,
                    ),
                    rx.fragment(),
                ),
                action_button(
                    "Next question",
                    "arrow-right",
                    primary=True,
                    on_click=QuickMathState.next_question,
                ),
                spacing="2",
                align="start",
                margin_top="4px",
            ),
        ),
        rx.cond(
            QuickMathState.result_message != "",
            rx.cond(
                QuickMathState.current_answer.submitted == "",
                rx.text(QuickMathState.result_message, font_size="12px", color=ACCENT_TEXT, margin_top="8px"),
                rx.fragment(),
            ),
        ),
        padding="18px",
    )


def quick_math_main() -> rx.Component:
    return rx.vstack(
        ui_card(
            rx.text("Start a drill", font_size="14px", font_weight="500", color=TEXT, margin_bottom="10px"),
            rx.hstack(
                rx.vstack(
                    rx.text("Type", font_size="11px", color=MUTED),
                    rx.select(
                        ["mixed", "addition", "subtraction", "multiplication", "division", "percentages", "squares", "cubes"],
                        value=QuickMathState.question_type,
                        on_change=QuickMathState.set_question_type,
                        width="100%",
                    ),
                    spacing="1",
                    align="start",
                    flex="1",
                ),
                rx.vstack(
                    rx.text("Difficulty", font_size="11px", color=MUTED),
                    rx.select(
                        ["easy", "medium", "hard"],
                        value=QuickMathState.difficulty,
                        on_change=QuickMathState.set_difficulty,
                        width="100%",
                    ),
                    spacing="1",
                    align="start",
                    flex="1",
                ),
                rx.vstack(
                    rx.text("Questions", font_size="11px", color=MUTED),
                    rx.select(
                        ["10", "20", "50"],
                        value=QuickMathState.question_count,
                        on_change=QuickMathState.set_question_count,
                        width="100%",
                    ),
                    spacing="1",
                    align="start",
                    flex="1",
                ),
                spacing="3",
                width="100%",
                wrap="wrap",
                margin_bottom="12px",
            ),
            action_button(
                "Start session",
                "play",
                primary=True,
                on_click=QuickMathState.start_session,
            ),
            padding="16px",
            margin_bottom="14px",
        ),
        rx.cond(
            QuickMathState.active,
            session_panel(),
            rx.cond(
                QuickMathState.answered_count > 0,
                ui_card(
                    rx.text("Session complete", font_size="16px", font_weight="600", color=TEXT, margin_bottom="8px"),
                    rx.grid(
                        rx.vstack(rx.text("Score", font_size="11px", color=MUTED), rx.text(QuickMathState.score, " / ", QuickMathState.questions.length(), font_size="18px", color=TEXT), spacing="0"),
                        rx.vstack(rx.text("Accuracy", font_size="11px", color=MUTED), rx.text(QuickMathState.accuracy, font_size="18px", color=TEXT), spacing="0"),
                        rx.vstack(rx.text("Average time", font_size="11px", color=MUTED), rx.text(QuickMathState.average_time, font_size="18px", color=TEXT), spacing="0"),
                        columns=rx.breakpoints(initial="3", sm="3"),
                        spacing="3",
                        width="100%",
                    ),
                    rx.cond(
                        QuickMathState.mistakes.length() > 0,
                        rx.vstack(
                            rx.text("Review mistakes", font_size="13px", font_weight="500", color=TEXT, margin_top="14px"),
                            rx.foreach(QuickMathState.mistakes, mistake_row),
                            spacing="2",
                            width="100%",
                        ),
                    ),
                    padding="16px",
                ),
                empty_panel("calculator", "Choose a drill and start your first session."),
            ),
        ),
        rx.cond(
            QuickMathState.result_message != "",
            rx.text(QuickMathState.result_message, font_size="12px", color=ACCENT_TEXT, margin_top="8px"),
        ),
        ui_card(
            rx.text("Best results", font_size="14px", font_weight="500", color=TEXT, margin_bottom="8px"),
            rx.hstack(
                rx.text("Best score: ", font_size="12px", color=MUTED),
                rx.text(QuickMathState.best_score, font_size="12px", font_weight="600", color=TEXT),
                rx.text(" · Best accuracy: ", font_size="12px", color=MUTED),
                rx.text(QuickMathState.best_accuracy, "%", font_size="12px", font_weight="600", color=TEXT),
                spacing="1",
                margin_bottom="8px",
            ),
            rx.cond(
                QuickMathState.recent_sessions.length() > 0,
                rx.vstack(
                    rx.foreach(
                        QuickMathState.recent_sessions,
                        lambda session: rx.hstack(
                            rx.text(session.completed_at, font_size="11px", color=MUTED, width="100px"),
                            rx.text(session.question_type + " · " + session.difficulty, font_size="11px", color=TEXT, flex="1"),
                            rx.text(session.score, " / ", session.question_count, font_size="11px", color=TEXT),
                            rx.text(session.accuracy, "%", font_size="11px", color=TEXT),
                            width="100%",
                            padding="6px 0",
                            border_bottom=BORDER,
                        ),
                    ),
                    spacing="0",
                    width="100%",
                ),
                rx.text("Complete a session to save your results.", font_size="11px", color=MUTED),
            ),
            padding="16px",
            margin_top="14px",
        ),
        spacing="0",
        width="100%",
    )


def quick_math_page() -> rx.Component:
    return app_shell(
        active_path="/quick-math",
        title="Quick Math",
        subtitle="Build speed with focused arithmetic drills",
        main_content=quick_math_main(),
        on_mount=[
            LoginState.require_login,
            QuickMathState.on_load,
            ThemeState.load_theme_from_storage,
        ],
    )
