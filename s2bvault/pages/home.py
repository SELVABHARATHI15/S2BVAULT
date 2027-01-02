"""Home page — Teambase-style dashboard."""

import reflex as rx

from s2bvault.components.layout import (
    ACCENT,
    ACCENT_BG,
    ACCENT_TEXT,
    BORDER,
    CARD_BG,
    MUTED,
    TEXT,
    app_shell,
    status_dot,
    ui_card,
)
from s2bvault.state.commands import CommandsState
from s2bvault.state.theme import ThemeState
from s2bvault.state.auth import LoginState
from s2bvault.services.ai_agent import AI_PROVIDER


def stat_card(label: str, value: rx.Var | str, icon: str, accent_bg: str, accent_color: str) -> rx.Component:
    return ui_card(
        rx.hstack(
            rx.center(
                rx.icon(icon, size=20, color=accent_color),
                width="44px",
                height="44px",
                background=accent_bg,
                border_radius="10px",
            ),
            rx.vstack(
                rx.text(label, font_size="12px", color=MUTED),
                rx.text(value, font_size="18px", font_weight="500", color=TEXT),
                spacing="0",
                align="start",
            ),
            spacing="3",
            align="center",
            width="100%",
        ),
        padding="16px",
    )


def feature_card(title: str, description: str, href: str, icon: str, accent_bg: str, accent_color: str) -> rx.Component:
    return rx.link(
        ui_card(
            rx.center(
                rx.icon(icon, size=22, color=accent_color),
                width="50px",
                height="50px",
                background=accent_bg,
                border_radius="50%",
                margin_bottom="10px",
            ),
            rx.text(title, font_size="13px", font_weight="500", color=TEXT, text_align="center", margin_bottom="4px"),
            rx.text(description, font_size="11px", color=MUTED, text_align="center", line_height="1.4"),
            display="flex",
            flex_direction="column",
            align_items="center",
            padding="18px 12px 14px",
            _hover={"border": f"0.5px solid {ACCENT}", "background": ACCENT_BG},
        ),
        href=href,
        text_decoration="none",
        width="100%",
    )


def home_main() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            status_dot(CommandsState.db_connected, "MongoDB connected", "MongoDB offline"),
            status_dot(
                CommandsState.ollama_connected,
                f"{'Groq' if AI_PROVIDER == 'groq' else 'Ollama'} ready ({CommandsState.ollama_model})",
                "AI offline — vault search fallback",
            ),
            spacing="4",
            margin_bottom="16px",
            wrap="wrap",
        ),
        rx.cond(
            CommandsState.ai_insight != "",
            ui_card(
                rx.hstack(
                    rx.center(
                        rx.icon("sparkles", size=18, color=ACCENT_TEXT),
                        width="40px",
                        height="40px",
                        background=ACCENT_BG,
                        border_radius="10px",
                    ),
                    rx.vstack(
                        rx.text("AI insight", font_weight="500", font_size="13px", color=TEXT),
                        rx.text(CommandsState.ai_insight, font_size="13px", color=MUTED, line_height="1.5"),
                        spacing="1",
                        align="start",
                    ),
                    spacing="3",
                    align="start",
                    width="100%",
                ),
                padding="14px 16px",
                margin_bottom="20px",
            ),
        ),
        rx.text("Overview", font_size="10px", font_weight="600", color=MUTED, letter_spacing="0.07em", text_transform="uppercase", margin_bottom="10px"),
        rx.grid(
            stat_card("Saved commands", CommandsState.command_count, "terminal", "#E6F1FB", "#0C447C"),
            stat_card("AI status", rx.cond(CommandsState.ollama_connected, "Online", "Fallback"), "bot", "#E1F5EE", "#085041"),
            stat_card("Database", rx.cond(CommandsState.db_connected, "Connected", "Offline"), "database", "#EEEDFE", "#3C3489"),
            columns=rx.breakpoints(initial="1", sm="3"),
            spacing="3",
            width="100%",
            margin_bottom="24px",
        ),
        rx.text("Tools", font_size="10px", font_weight="600", color=MUTED, letter_spacing="0.07em", text_transform="uppercase", margin_bottom="10px"),
        rx.box(
            feature_card(
                "Command Vault",
                "Save network, git, and Windows commands. Ask AI to find the right one.",
                "/commands",
                "terminal",
                "#E6F1FB",
                "#0C447C",
            ),
            feature_card(
                "PDF Merge",
                "Import multiple PDFs, merge them, and download the result.",
                "/pdf-merge",
                "file-stack",
                "#E1F5EE",
                "#085041",
            ),
            feature_card(
                "Aptitude Practice",
                "Practice topic-based questions, track your answers, and retry mistakes.",
                "/aptitude",
                "brain",
                ACCENT_BG,
                ACCENT_TEXT,
            ),
            feature_card(
                "Manage Questions",
                "Add and maintain your aptitude question bank.",
                "/aptitude/manage",
                "list-checks",
                "#EEEDFE",
                "#3C3489",
            ),
            feature_card(
                "Quick Math",
                "Sharpen arithmetic speed with timed practice sessions.",
                "/quick-math",
                "calculator",
                "#E1F5EE",
                "#085041",
            ),
            display="grid",
            grid_template_columns="repeat(auto-fill, minmax(155px, 1fr))",
            gap="10px",
            width="100%",
        ),
        spacing="0",
        width="100%",
    )


def index() -> rx.Component:
    return app_shell(
        active_path="/",
        title="Welcome to S2B Vault",
        subtitle="Store CMD commands, chat with your local AI agent, and merge PDFs",
        main_content=home_main(),
        command_count=CommandsState.command_count,
        on_mount=[LoginState.require_login, CommandsState.on_load, ThemeState.load_theme_from_storage],
    )
