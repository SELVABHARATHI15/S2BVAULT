"""A one-question-at-a-time aptitude practice page."""

import reflex as rx

from s2bvault.components.layout import (
    ACCENT,
    ACCENT_BG,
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
from s2bvault.state.aptitude_practice import AptitudePracticeState
from s2bvault.state.auth import LoginState
from s2bvault.state.theme import ThemeState


def option_button(option: rx.Var) -> rx.Component:
    selected = AptitudePracticeState.current_answer.selected == option.letter
    return rx.button(
        rx.hstack(
            rx.center(
                option.letter,
                width="28px",
                height="28px",
                border_radius="8px",
                background=rx.cond(selected, ACCENT, ACCENT_BG),
                color=rx.cond(selected, "white", ACCENT_TEXT),
                font_weight="600",
                font_size="12px",
                flex_shrink="0",
            ),
            rx.text(option.text, font_size="13px", color=TEXT, text_align="left", white_space="pre-wrap"),
            spacing="3",
            align="center",
            width="100%",
        ),
        on_click=AptitudePracticeState.choose_answer(option.letter),
        disabled=AptitudePracticeState.current_answer.selected != "",
        width="100%",
        padding="10px 12px",
        border=BORDER_STRONG,
        border_radius="9px",
        background=rx.cond(selected, ACCENT_BG, CARD_BG),
        cursor="pointer",
        text_align="left",
        _hover={"border_color": ACCENT},
    )


def practice_question() -> rx.Component:
    return ui_card(
        rx.hstack(
            rx.badge(AptitudePracticeState.current_question.topic, color_scheme="blue", variant="soft"),
            rx.spacer(),
            rx.text(
                f"{AptitudePracticeState.current_index + 1} / {AptitudePracticeState.questions.length()}",
                font_size="12px",
                color=MUTED,
            ),
            width="100%",
            align="center",
            margin_bottom="12px",
        ),
        rx.text(
            AptitudePracticeState.current_question.question,
            font_size="17px",
            line_height="1.5",
            font_weight="500",
            color=TEXT,
            white_space="pre-wrap",
            margin_bottom="16px",
        ),
        rx.vstack(
            rx.foreach(AptitudePracticeState.current_question.options, option_button),
            spacing="2",
            width="100%",
        ),
        rx.cond(
            AptitudePracticeState.current_answer.selected != "",
            rx.box(
                rx.hstack(
                    rx.icon(
                        rx.cond(
                            AptitudePracticeState.current_answer.scored,
                            rx.cond(AptitudePracticeState.current_answer.correct, "check", "x"),
                            "info",
                        ),
                        size=17,
                        color=rx.cond(
                            AptitudePracticeState.current_answer.scored,
                            rx.cond(AptitudePracticeState.current_answer.correct, "#16803c", "#dc2626"),
                            ACCENT_TEXT,
                        ),
                    ),
                    rx.text(
                        rx.cond(
                            AptitudePracticeState.current_answer.scored,
                            rx.cond(AptitudePracticeState.current_answer.correct, "Correct", "Incorrect"),
                            "No answer saved for this question — this attempt was not scored.",
                        ),
                        font_size="13px",
                        font_weight="500",
                        color=rx.cond(
                            AptitudePracticeState.current_answer.scored,
                            rx.cond(AptitudePracticeState.current_answer.correct, "#16803c", "#dc2626"),
                            ACCENT_TEXT,
                        ),
                    ),
                    spacing="2",
                    align="center",
                ),
                rx.cond(
                    AptitudePracticeState.current_answer.scored,
                    rx.vstack(
                        rx.text(
                            "Correct option: " + AptitudePracticeState.current_correct_option,
                            font_size="12px",
                            color=TEXT,
                            margin_top="8px",
                        ),
                        rx.text(
                            AptitudePracticeState.current_question.explanation,
                            font_size="12px",
                            color=MUTED,
                            white_space="pre-wrap",
                        ),
                        spacing="1",
                        align="start",
                        width="100%",
                    ),
                    rx.cond(
                        AptitudePracticeState.current_question.explanation != "",
                        rx.text(
                            AptitudePracticeState.current_question.explanation,
                            font_size="12px",
                            color=MUTED,
                            margin_top="8px",
                        ),
                    ),
                ),
                padding="12px",
                margin_top="14px",
                border=BORDER,
                border_radius="9px",
                background=ACCENT_BG,
            ),
        ),
        padding="20px",
    )


def practice_main() -> rx.Component:
    return rx.vstack(
        ui_card(
            rx.hstack(
                rx.vstack(
                    rx.text("Topic", font_size="11px", color=MUTED),
                    rx.select(
                        AptitudePracticeState.topic_options,
                        value=AptitudePracticeState.topic_filter,
                        on_change=AptitudePracticeState.set_topic_filter,
                        width="220px",
                    ),
                    spacing="1",
                    align="start",
                ),
                rx.hstack(
                    rx.switch(
                        checked=AptitudePracticeState.shuffle_questions,
                        on_change=AptitudePracticeState.set_shuffle,
                        color_scheme="blue",
                    ),
                    rx.text("Shuffle", font_size="13px", color=TEXT),
                    spacing="2",
                    align="center",
                ),
                rx.spacer(),
                action_button(
                    "Retry wrong answers",
                    "rotate-ccw",
                    on_click=AptitudePracticeState.retry_wrong_answers,
                ),
                width="100%",
                align="center",
                wrap="wrap",
            ),
            padding="12px 14px",
            margin_bottom="14px",
        ),
        rx.grid(
            ui_card(
                rx.text("Session score", font_size="11px", color=MUTED),
                rx.text(
                    AptitudePracticeState.session_correct,
                    " / ",
                    AptitudePracticeState.session_scored,
                    font_size="21px",
                    font_weight="600",
                    color=TEXT,
                ),
                rx.text("only questions with a saved answer are scored", font_size="10px", color=MUTED),
                padding="12px 14px",
            ),
            ui_card(
                rx.text("Answered", font_size="11px", color=MUTED),
                rx.text(
                    AptitudePracticeState.session_answered,
                    " / ",
                    AptitudePracticeState.questions.length(),
                    font_size="21px",
                    font_weight="600",
                    color=TEXT,
                ),
                padding="12px 14px",
            ),
            columns=rx.breakpoints(initial="2", sm="2"),
            spacing="2",
            width="100%",
            margin_bottom="14px",
        ),
        rx.cond(
            AptitudePracticeState.questions.length() == 0,
            empty_panel("brain", "No questions yet. Add questions from Manage Aptitude."),
            practice_question(),
        ),
        rx.hstack(
            action_button(
                "Previous",
                "arrow-left",
                on_click=AptitudePracticeState.previous_question,
            ),
            rx.spacer(),
            rx.text(AptitudePracticeState.session_message, font_size="11px", color=MUTED),
            rx.spacer(),
            action_button(
                "Next",
                "arrow-right",
                primary=True,
                on_click=AptitudePracticeState.next_question,
            ),
            spacing="2",
            width="100%",
            align="center",
            margin_top="12px",
        ),
        spacing="0",
        width="100%",
    )


def aptitude_page() -> rx.Component:
    return app_shell(
        active_path="/aptitude",
        title="Aptitude Practice",
        subtitle="Practice one question at a time and review every answer",
        main_content=practice_main(),
        on_mount=[
            LoginState.require_login,
            AptitudePracticeState.on_load,
            ThemeState.load_theme_from_storage,
        ],
    )
