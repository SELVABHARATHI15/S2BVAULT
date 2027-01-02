"""Command vault and AI agent page — Teambase-style layout."""

import reflex as rx

from s2bvault.components.layout import (
    ACCENT,
    ACCENT_BG,
    ACCENT_TEXT,
    BG,
    BORDER,
    BORDER_STRONG,
    CARD_BG,
    MUTED,
    TEXT,
    action_button,
    app_shell,
    detail_panel,
    empty_panel,
    info_row,
    search_input,
    section_title,
    status_dot,
    tag_chip,
    toolbar_button,
    type_avatar,
    ui_card,
)
from s2bvault.state.commands import COMMAND_TYPES, CommandsState
from s2bvault.services.ai_agent import AI_PROVIDER
from s2bvault.state.theme import ThemeState
from s2bvault.state.auth import LoginState


def filter_tab(tab_key: str, label: str) -> rx.Component:
    is_active = CommandsState.filter_type == tab_key
    return rx.button(
        rx.hstack(
            rx.text(label, font_size="13px"),
            rx.text(
                CommandsState.command_count,
                font_size="10px",
                color=MUTED,
                background=BG,
                padding="1px 6px",
                border_radius="10px",
            ),
            spacing="1",
            align="center",
        ),
        on_click=CommandsState.set_filter(tab_key),
        font_size="13px",
        padding="8px 14px",
        color=rx.cond(is_active, ACCENT_TEXT, MUTED),
        font_weight=rx.cond(is_active, "500", "400"),
        background="transparent",
        border="none",
        border_bottom=rx.cond(is_active, f"2px solid {ACCENT}", "2px solid transparent"),
        margin_bottom="-0.5px",
        cursor="pointer",
        variant="ghost",
    )


def command_card(cmd: rx.Var) -> rx.Component:
    selected = CommandsState.selected_command_id == cmd.id
    return ui_card(
        rx.hstack(
            type_avatar(cmd.type),
            rx.vstack(
                rx.text(
                    cmd.command,
                    font_size="13px",
                    font_weight="500",
                    color=rx.cond(selected, ACCENT_TEXT, TEXT),
                    word_break="break-word",
                ),
                rx.hstack(
                    rx.text(
                        cmd.type,
                        font_size="11px",
                        color=rx.cond(selected, ACCENT_TEXT, MUTED),
                        text_transform="capitalize",
                    ),
                    rx.text("•", font_size="11px", color=MUTED),
                    rx.text(
                        cmd.description,
                        font_size="11px",
                        color=MUTED,
                        flex="1",
                        white_space="nowrap",
                        overflow="hidden",
                        text_overflow="ellipsis",
                    ),
                    spacing="1",
                    align="center",
                    width="100%",
                ),
                spacing="0",
                align="start",
                flex="1",
                min_width="0",
            ),
            spacing="3",
            align="center",
            width="100%",
        ),
        selected=selected,
        on_click=CommandsState.select_command(cmd.id),
        padding="12px 16px",
    )


def command_detail(cmd: rx.Var) -> rx.Component:
    return rx.vstack(
        rx.box(
            rx.vstack(
                type_avatar(cmd.type),
                rx.text(cmd.command, font_size="16px", font_weight="500", color=TEXT, margin_top="12px", text_align="center"),
                rx.text(cmd.type, font_size="13px", color=MUTED, text_transform="capitalize", margin_bottom="14px"),
                rx.hstack(
                    action_button("Copy", "copy", primary=True, on_click=CommandsState.copy_command(cmd.command)),
                    action_button("Delete", "trash-2", on_click=lambda: CommandsState.delete_command(cmd.id)),
                    spacing="2",
                    justify="center",
                ),
                spacing="2",
                align="center",
                width="100%",
            ),
            padding="24px 20px 18px",
            border_bottom=BORDER,
            width="100%",
        ),
        rx.box(
            section_title("Details"),
            info_row("file-text", "Command", rx.code(cmd.command, font_size="12px")),
            info_row("tag", "Type", rx.text(cmd.type, text_transform="capitalize")),
            info_row("align-left", "Description", rx.text(cmd.description)),
            rx.cond(
                cmd.ai_tip != "",
                rx.box(
                    section_title("AI tip"),
                    rx.hstack(
                        rx.icon("sparkles", size=14, color=ACCENT),
                        rx.text(cmd.ai_tip, font_size="13px", color=ACCENT_TEXT),
                        spacing="2",
                        align="start",
                    ),
                    margin_top="8px",
                ),
                rx.fragment(),
            ),
            padding="16px 20px",
            width="100%",
        ),
        spacing="0",
        width="100%",
    )


def command_detail_panel() -> rx.Component:
    return detail_panel(
        rx.cond(
            CommandsState.selected_command_id != "",
            rx.foreach(
                CommandsState.commands,
                lambda cmd: rx.cond(
                    CommandsState.selected_command_id == cmd.id,
                    command_detail(cmd),
                ),
            ),
            empty_panel("terminal", "Select a command to view details and actions"),
        ),
        rx.box(
            rx.divider(margin_y="0"),
            rx.box(
                section_title("AI Assistant"),
                rx.badge(
                    rx.cond(
                        CommandsState.ollama_connected,
                        "Groq connected" if AI_PROVIDER == "groq" else "Ollama connected",
                        "Vault search",
                    ),
                    color_scheme=rx.cond(CommandsState.ollama_connected, "green", "orange"),
                    variant="soft",
                    margin_bottom="8px",
                ),
                rx.box(
                    rx.cond(
                        CommandsState.chat_messages.length() == 0,
                        rx.text("Loading...", font_size="12px", color=MUTED),
                        rx.vstack(
                            rx.foreach(
                                CommandsState.chat_messages,
                                lambda m: rx.box(
                                    rx.text(
                                        rx.cond(m.role == "user", "You", "S2B AI"),
                                        font_size="10px",
                                        font_weight="600",
                                        color=rx.cond(m.role == "user", ACCENT_TEXT, "#085041"),
                                    ),
                                    rx.text(m.content, font_size="12px", white_space="pre-wrap", line_height="1.5"),
                                    padding="8px 10px",
                                    border_radius="8px",
                                    background=rx.cond(m.role == "user", ACCENT_BG, CARD_BG),
                                    border=BORDER,
                                    margin_bottom="6px",
                                    width="100%",
                                ),
                            ),
                            rx.cond(
                                CommandsState.chat_loading,
                                rx.hstack(rx.spinner(size="1"), rx.text("Thinking...", font_size="11px", color=MUTED), spacing="2"),
                            ),
                            spacing="1",
                            width="100%",
                        ),
                    ),
                    height="220px",
                    overflow_y="auto",
                    margin_bottom="8px",
                ),
                rx.box(
                    rx.foreach(CommandsState.suggested_prompts, quick_prompt_chip),
                    display="flex",
                    flex_wrap="wrap",
                    gap="4px",
                    margin_bottom="8px",
                ),
                rx.hstack(
                    rx.input(
                        placeholder="Ask the AI...",
                        value=CommandsState.chat_input,
                        on_change=CommandsState.set_chat_input,
                        on_key_down=CommandsState.handle_chat_key,
                        size="2",
                        flex="1",
                        font_size="12px",
                    ),
                    rx.icon_button(
                        rx.icon("send", size=14),
                        on_click=CommandsState.send_chat,
                        loading=CommandsState.chat_loading,
                        size="1",
                        background=ACCENT,
                        color="white",
                    ),
                    spacing="2",
                    width="100%",
                ),
                padding="16px 20px",
                width="100%",
            ),
        ),
    )


def quick_prompt_chip(prompt: rx.Var) -> rx.Component:
    return rx.button(
        prompt,
        on_click=lambda: CommandsState.ask_quick_prompt(prompt),
        size="1",
        variant="outline",
        font_size="10px",
        padding="2px 8px",
        disabled=CommandsState.chat_loading,
    )


def add_command_form() -> rx.Component:
    return ui_card(
        rx.hstack(
            rx.icon("plus-circle", size=16, color=ACCENT),
            rx.text("Add new command", font_size="14px", font_weight="500"),
            spacing="2",
            align="center",
            margin_bottom="12px",
        ),
        rx.input(
            placeholder="e.g. ipconfig /all",
            value=CommandsState.new_command,
            on_change=CommandsState.set_new_command,
            width="100%",
            size="2",
            margin_bottom="8px",
            border=BORDER_STRONG,
            border_radius="8px",
        ),
        rx.select(
            CommandsState.available_types,
            value=CommandsState.new_type,
            on_change=CommandsState.set_new_type,
            width="100%",
            size="2",
            margin_bottom="8px",
        ),
        rx.text_area(
            placeholder="What does this command do?",
            value=CommandsState.new_description,
            on_change=CommandsState.set_new_description,
            width="100%",
            rows="2",
            size="2",
            margin_bottom="8px",
        ),
        rx.hstack(
            action_button(
                "AI suggest",
                "sparkles",
                on_click=CommandsState.suggest_description,
                loading=CommandsState.description_loading,
            ),
            action_button("Save", "save", primary=True, on_click=CommandsState.add_command),
            spacing="2",
            margin_bottom="8px",
        ),
        rx.cond(
            CommandsState.form_message != "",
            rx.text(CommandsState.form_message, font_size="12px", color=ACCENT_TEXT),
        ),
        padding="16px",
        margin_bottom="16px",
    )


def bulk_import_form() -> rx.Component:
    return ui_card(
        rx.hstack(
            rx.icon("upload", size=16, color=ACCENT),
            rx.text("Bulk Import", font_size="14px", font_weight="500"),
            spacing="2",
            align="center",
            margin_bottom="12px",
        ),
        rx.text(
            "Upload CSV or Excel file with columns: command, type, description",
            font_size="12px",
            color=MUTED,
            margin_bottom="12px",
        ),
        rx.upload(
            rx.vstack(
                rx.center(
                    rx.icon("file-spreadsheet", size=24, color=ACCENT),
                    width="50px",
                    height="50px",
                    background=ACCENT_BG,
                    border_radius="50%",
                    margin_bottom="8px",
                ),
                rx.text("Select CSV or Excel file", font_size="13px", font_weight="500", color=TEXT),
                rx.text("Drag and drop or click to browse", font_size="11px", color=MUTED),
                spacing="1",
                align="center",
            ),
            id="import_upload",
            accept={
                "text/csv": [".csv"],
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"],
            },
            border=f"2px dashed {MUTED}",
            padding="2rem",
            border_radius="12px",
            width="100%",
            background=BG if False else CARD_BG,
        ),
        rx.hstack(
            action_button(
                "Parse File",
                "file-search",
                primary=True,
                on_click=CommandsState.handle_import_upload(rx.upload_files(upload_id="import_upload")),
                loading=CommandsState.import_loading,
            ),
            spacing="2",
            margin_top="12px",
        ),
        rx.cond(
            CommandsState.import_message != "",
            rx.text(CommandsState.import_message, font_size="12px", color=ACCENT_TEXT, margin_top="8px"),
        ),
        rx.cond(
            CommandsState.import_results.length() > 0,
            rx.box(
                rx.hstack(
                    rx.switch(
                        checked=CommandsState.skip_duplicates,
                        on_change=CommandsState.set_skip_duplicates,
                        color_scheme="blue",
                    ),
                    rx.text("Skip duplicate commands", font_size="13px", color=TEXT),
                    spacing="2",
                    align="center",
                    margin_top="12px",
                ),
                rx.box(
                    rx.text("Import Preview", font_size="13px", font_weight="500", color=TEXT, margin_bottom="8px"),
                    rx.box(
                        rx.foreach(
                            CommandsState.import_results,
                            lambda item: rx.box(
                                rx.hstack(
                                    rx.cond(
                                        item.error != "",
                                        rx.icon("x-circle", size=16, color="#ef4444"),
                                        rx.cond(
                                            item.is_duplicate,
                                            rx.icon("alert-circle", size=16, color="#f59e0b"),
                                            rx.icon("check-circle", size=16, color="#10b981"),
                                        ),
                                    ),
                                    rx.vstack(
                                        rx.text(item.command, font_size="13px", font_weight="500", color=TEXT),
                                        rx.hstack(
                                            rx.text(item.type, font_size="11px", color=MUTED, text_transform="capitalize"),
                                            rx.text("•", font_size="11px", color=MUTED),
                                            rx.text(item.description, font_size="11px", color=MUTED, flex="1"),
                                            spacing="1",
                                            align="center",
                                        ),
                                        spacing="0",
                                        align="start",
                                        flex="1",
                                    ),
                                    spacing="2",
                                    align="start",
                                    width="100%",
                                ),
                                padding="8px 12px",
                                background=rx.cond(
                                    item.error != "",
                                    "#fef2f2",
                                    rx.cond(item.is_duplicate, "#fffbeb", CARD_BG),
                                ),
                                border=BORDER,
                                border_radius="8px",
                                margin_bottom="6px",
                            ),
                        ),
                        max_height="300px",
                        overflow_y="auto",
                        padding="8px",
                        background=BG,
                        border_radius="8px",
                        margin_top="8px",
                    ),
                    rx.hstack(
                        action_button("Cancel", "x", on_click=CommandsState.toggle_import_form),
                        action_button(
                            "Import Commands",
                            "download",
                            primary=True,
                            on_click=CommandsState.confirm_bulk_import,
                        ),
                        spacing="2",
                        margin_top="12px",
                        justify="end",
                        width="100%",
                    ),
                    margin_top="12px",
                ),
            ),
        ),
        padding="16px",
        margin_bottom="16px",
    )


def commands_toolbar() -> rx.Component:
    return rx.hstack(
        search_input(
            "Search by command, type, or description…",
            CommandsState.search_query,
            CommandsState.set_search_query,
        ),
        toolbar_button("AI comments", "sparkles", on_click=CommandsState.load_command_tips),
        action_button("Import", "upload", on_click=CommandsState.toggle_import_form),
        action_button("Add", "plus", primary=True, on_click=CommandsState.toggle_add_form),
        spacing="2",
        align="center",
        width="100%",
        padding="0 24px",
    )


def filter_tabs() -> rx.Component:
    return rx.hstack(
        filter_tab("all", "All"),
        rx.foreach(
            CommandsState.available_types,
            lambda cmd_type: filter_tab(cmd_type, cmd_type.capitalize()),
        ),
        spacing="0",
        border_bottom=BORDER,
        padding="0 24px",
        margin_top="16px",
        width="100%",
    )


def commands_main() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            status_dot(CommandsState.db_connected, "Database online", "Database offline"),
            status_dot(CommandsState.ollama_connected, "Full AI enabled", "Vault search mode"),
            spacing="4",
            margin_bottom="12px",
            wrap="wrap",
        ),
        rx.cond(
            CommandsState.db_connected == False,
            rx.callout("MongoDB is offline. Commands won't save until MongoDB is running.", icon="triangle_alert", color_scheme="red", size="1", margin_bottom="12px"),
        ),
        rx.cond(
            CommandsState.ai_insight != "",
            ui_card(
                rx.hstack(
                    rx.icon("bot", size=18, color=ACCENT_TEXT),
                    rx.text(CommandsState.ai_insight, font_size="13px", color="#5c5b57", line_height="1.5", flex="1"),
                    rx.icon_button(rx.icon("refresh-cw", size=14), on_click=CommandsState.refresh_insight, variant="ghost", size="1"),
                    spacing="3",
                    align="start",
                    width="100%",
                ),
                padding="12px 16px",
                margin_bottom="16px",
            ),
        ),
        rx.cond(CommandsState.show_add_form, add_command_form(), rx.fragment()),
        rx.cond(CommandsState.show_import_form, bulk_import_form(), rx.fragment()),
        rx.cond(
            CommandsState.display_commands.length() == 0,
            empty_panel("inbox", "No commands found. Add one or adjust your search."),
            rx.box(
                rx.foreach(CommandsState.display_commands, command_card),
                display="flex",
                flex_direction="column",
                gap="8px",
                width="100%",
            ),
        ),
        spacing="0",
        width="100%",
    )


def commands_page() -> rx.Component:
    return app_shell(
        active_path="/commands",
        title="Command Vault",
        subtitle="Browse, save, and query your Windows CMD commands with AI",
        main_content=commands_main(),
        right_panel=command_detail_panel(),
        toolbar=commands_toolbar(),
        tabs=filter_tabs(),
        command_count=CommandsState.command_count,
        on_mount=[LoginState.require_login, CommandsState.on_load, ThemeState.load_theme_from_storage],
    )
