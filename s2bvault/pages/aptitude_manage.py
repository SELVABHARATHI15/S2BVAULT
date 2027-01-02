"""Admin page for creating and maintaining aptitude questions."""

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
    search_input,
    ui_card,
)
from s2bvault.state.auth import LoginState
from s2bvault.state.aptitude_manage import AptitudeManageState
from s2bvault.state.theme import ThemeState


def _text_input(placeholder: str, value: rx.Var, handler) -> rx.Component:
    return rx.input(
        placeholder=placeholder,
        value=value,
        on_change=handler,
        width="100%",
        size="2",
        border=BORDER_STRONG,
        border_radius="8px",
        background=CARD_BG,
        color=TEXT,
    )


def admin_access_card() -> rx.Component:
    return ui_card(
        rx.hstack(
            rx.icon("lock-keyhole", size=17, color=ACCENT),
            rx.text("Admin access", font_size="14px", font_weight="500", color=TEXT),
            rx.spacer(),
            rx.badge(
                rx.cond(AptitudeManageState.admin_unlocked, "Unlocked", "Locked"),
                color_scheme=rx.cond(AptitudeManageState.admin_unlocked, "green", "gray"),
            ),
            width="100%",
            align="center",
            margin_bottom="10px",
        ),
        rx.text(
            "Enter ADMIN_PIN to enable question changes and imports. Access expires after 15 minutes.",
            font_size="12px",
            color=MUTED,
            margin_bottom="10px",
        ),
        rx.form(
            rx.hstack(
                rx.input(
                    id="aptitude_admin_pin",
                    name="pin",
                    placeholder="Admin PIN",
                    type="password",
                    size="2",
                    flex="1",
                    border=BORDER_STRONG,
                    border_radius="8px",
                    background=CARD_BG,
                    color=TEXT,
                ),
                rx.button("Unlock", type="submit", size="2"),
                spacing="2",
                width="100%",
            ),
            on_submit=AptitudeManageState.unlock_admin,
            reset_on_submit=True,
            width="100%",
        ),
        rx.cond(
            AptitudeManageState.admin_message != "",
            rx.text(AptitudeManageState.admin_message, font_size="12px", color=ACCENT_TEXT, margin_top="8px"),
        ),
        padding="14px 16px",
        margin_bottom="14px",
    )


def question_form() -> rx.Component:
    return ui_card(
        rx.text(
            rx.cond(AptitudeManageState.editing_id != "", "Edit question", "Add question"),
            font_size="14px",
            font_weight="500",
            color=TEXT,
            margin_bottom="12px",
        ),
        _text_input("Topic", AptitudeManageState.form_topic, AptitudeManageState.set_form_topic),
        rx.text_area(
            placeholder="Question",
            value=AptitudeManageState.form_question,
            on_change=AptitudeManageState.set_form_question,
            width="100%",
            rows="3",
            size="2",
            margin_top="8px",
            border=BORDER_STRONG,
            border_radius="8px",
            background=CARD_BG,
            color=TEXT,
        ),
        rx.text("Options (at least two)", font_size="12px", color=MUTED, margin_top="12px", margin_bottom="6px"),
        rx.grid(
            _text_input("A", AptitudeManageState.form_option_a, AptitudeManageState.set_form_option_a),
            _text_input("B", AptitudeManageState.form_option_b, AptitudeManageState.set_form_option_b),
            _text_input("C (optional)", AptitudeManageState.form_option_c, AptitudeManageState.set_form_option_c),
            _text_input("D (optional)", AptitudeManageState.form_option_d, AptitudeManageState.set_form_option_d),
            _text_input("E (optional)", AptitudeManageState.form_option_e, AptitudeManageState.set_form_option_e),
            columns=rx.breakpoints(initial="1", sm="2"),
            spacing="2",
            width="100%",
        ),
        rx.select(
            ["Not saved", "A", "B", "C", "D", "E"],
            value=rx.cond(AptitudeManageState.form_answer == "", "Not saved", AptitudeManageState.form_answer),
            on_change=AptitudeManageState.set_form_answer,
            width="100%",
            margin_top="10px",
        ),
        rx.text_area(
            placeholder="Explanation",
            value=AptitudeManageState.form_explanation,
            on_change=AptitudeManageState.set_form_explanation,
            width="100%",
            rows="3",
            size="2",
            margin_top="8px",
            border=BORDER_STRONG,
            border_radius="8px",
            background=CARD_BG,
            color=TEXT,
        ),
        rx.hstack(
            action_button("Save question", "save", primary=True, on_click=AptitudeManageState.save_question),
            action_button("Clear", "rotate-ccw", on_click=AptitudeManageState.clear_form),
            spacing="2",
            margin_top="12px",
            wrap="wrap",
        ),
        rx.cond(
            AptitudeManageState.form_message != "",
            rx.text(AptitudeManageState.form_message, font_size="12px", color=ACCENT_TEXT, margin_top="8px"),
        ),
        padding="16px",
        margin_bottom="14px",
    )


def question_row(question: rx.Var) -> rx.Component:
    return ui_card(
        rx.hstack(
            rx.vstack(
                rx.hstack(
                    rx.text(question.topic, font_size="11px", color=ACCENT_TEXT, font_weight="500"),
                    rx.cond(
                        question.answer == "",
                        rx.badge("No answer saved", color_scheme="orange", variant="soft"),
                        rx.fragment(),
                    ),
                    spacing="2",
                    align="center",
                ),
                rx.text(question.question, font_size="13px", color=TEXT, font_weight="500", white_space="pre-wrap"),
                rx.vstack(
                    rx.foreach(
                        question.options,
                        lambda option: rx.text(option, font_size="11px", color=MUTED),
                    ),
                    spacing="0",
                    align="start",
                ),
                spacing="1",
                align="start",
                flex="1",
                min_width="0",
            ),
            rx.vstack(
                action_button("Edit", "pencil", on_click=AptitudeManageState.edit_question(question.id)),
                action_button("Delete", "trash-2", on_click=AptitudeManageState.delete_question(question.id)),
                spacing="1",
            ),
            width="100%",
            align="start",
        ),
        padding="12px 14px",
    )


def import_preview_row(item: rx.Var) -> rx.Component:
    return rx.hstack(
        rx.icon(
            rx.cond(item.error != "", "x", rx.cond(item.is_duplicate, "triangle-alert", "check")),
            size=15,
            color=rx.cond(item.error != "", "#dc2626", rx.cond(item.is_duplicate, "#d97706", "#16a34a")),
        ),
        rx.vstack(
            rx.text(
                rx.cond(item.error != "", item.error, f"{item.topic}: {item.question}"),
                font_size="12px",
                color=TEXT,
            ),
            rx.text(
                rx.cond(
                    item.is_duplicate,
                    "Duplicate — will be skipped",
                    rx.cond(item.answer == "", "Answer: not saved", "Answer: " + item.answer),
                ),
                font_size="11px",
                color=MUTED,
            ),
            spacing="0",
            align="start",
            flex="1",
        ),
        spacing="2",
        width="100%",
        padding="8px",
        background=CARD_BG,
        border=BORDER,
        border_radius="8px",
    )


def import_form() -> rx.Component:
    return ui_card(
        rx.text("Import questions", font_size="14px", font_weight="500", color=TEXT, margin_bottom="6px"),
        rx.text(
            "CSV or XLSX columns: topic, question, option_a, option_b, option_c, option_d, option_e, answer, explanation. Up to 2 MB and 2,000 rows.",
            font_size="12px",
            color=MUTED,
            margin_bottom="10px",
        ),
        rx.upload(
            rx.vstack(
                rx.icon("file-spreadsheet", size=23, color=ACCENT),
                rx.text("Choose a .csv or .xlsx file", font_size="12px", color=TEXT),
                spacing="1",
                align="center",
            ),
            id="aptitude_import_upload",
            accept={
                "text/csv": [".csv"],
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"],
            },
            border=f"2px dashed {MUTED}",
            padding="18px",
            border_radius="10px",
            width="100%",
            background=CARD_BG,
        ),
        rx.hstack(
            action_button(
                "Preview file",
                "file-search",
                primary=True,
                on_click=AptitudeManageState.handle_import_upload(
                    rx.upload_files(upload_id="aptitude_import_upload")
                ),
                loading=AptitudeManageState.import_loading,
            ),
            spacing="2",
            margin_top="10px",
        ),
        rx.cond(
            AptitudeManageState.import_message != "",
            rx.text(AptitudeManageState.import_message, font_size="12px", color=ACCENT_TEXT, margin_top="8px"),
        ),
        rx.cond(
            AptitudeManageState.import_results.length() > 0,
            rx.vstack(
                rx.foreach(AptitudeManageState.import_results, import_preview_row),
                rx.hstack(
                    action_button("Import new questions", "download", primary=True, on_click=AptitudeManageState.confirm_import),
                    spacing="2",
                    justify="end",
                    width="100%",
                ),
                spacing="2",
                width="100%",
                margin_top="10px",
            ),
        ),
        padding="16px",
        margin_bottom="14px",
    )


def manage_main() -> rx.Component:
    return rx.vstack(
        admin_access_card(),
        question_form(),
        rx.cond(AptitudeManageState.show_import_form, import_form(), rx.fragment()),
        rx.hstack(
            search_input(
                "Search topic, question, or explanation",
                AptitudeManageState.search_query,
                AptitudeManageState.set_search_query,
            ),
            rx.select(
                AptitudeManageState.available_topics,
                value=AptitudeManageState.topic_filter,
                on_change=AptitudeManageState.set_topic_filter,
                width="180px",
            ),
            action_button("Import", "upload", on_click=AptitudeManageState.toggle_import_form),
            action_button(
                "Sync from Drive",
                "refresh-cw",
                on_click=AptitudeManageState.sync_from_drive,
                loading=AptitudeManageState.sync_loading,
            ),
            spacing="2",
            align="center",
            width="100%",
            margin_bottom="12px",
            wrap="wrap",
        ),
        rx.cond(
            AptitudeManageState.sync_message != "",
            ui_card(
                rx.text(AptitudeManageState.sync_message, font_size="12px", color=ACCENT_TEXT),
                rx.cond(
                    AptitudeManageState.sync_reasons.length() > 0,
                    rx.vstack(
                        rx.foreach(
                            AptitudeManageState.sync_reasons,
                            lambda reason: rx.text(reason, font_size="11px", color=MUTED),
                        ),
                        spacing="1",
                        align="start",
                        margin_top="8px",
                    ),
                ),
                padding="12px",
                margin_bottom="12px",
            ),
        ),
        rx.cond(
            AptitudeManageState.display_questions.length() == 0,
            empty_panel("clipboard-list", "No matching questions. Add a question or adjust your search."),
            rx.vstack(rx.foreach(AptitudeManageState.display_questions, question_row), spacing="2", width="100%"),
        ),
        spacing="0",
        width="100%",
    )


def aptitude_manage_page() -> rx.Component:
    return app_shell(
        active_path="/aptitude/manage",
        title="Manage Aptitude Questions",
        subtitle="Add, edit, search, and import your question bank",
        main_content=manage_main(),
        on_mount=[
            LoginState.require_login,
            AptitudeManageState.on_load,
            ThemeState.load_theme_from_storage,
        ],
    )
