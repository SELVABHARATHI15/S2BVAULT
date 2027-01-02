"""Shared layout — Teambase-inspired design from exampleui.txt."""

import reflex as rx

from s2bvault.state.auth import LoginState
from s2bvault.state.theme import ThemeState

# ─── Design tokens ───────────────────────────────────────────────────────────

# Light theme colors
LIGHT_BG = "#f0efea"
LIGHT_SIDEBAR_BG = "#f8f7f4"
LIGHT_PANEL_BG = "#f8f7f4"
LIGHT_TEXT = "#1a1917"
LIGHT_MUTED = "#9b9a96"
LIGHT_ACCENT = "#378add"
LIGHT_ACCENT_TEXT = "#185fa5"
LIGHT_ACCENT_BG = "#e6f1fb"
LIGHT_BORDER = "0.5px solid rgba(0,0,0,0.1)"
LIGHT_BORDER_STRONG = "0.5px solid rgba(0,0,0,0.18)"
LIGHT_CARD_BG = "#ffffff"

# Dark theme colors
DARK_BG = "#1a1a1a"
DARK_SIDEBAR_BG = "#242424"
DARK_PANEL_BG = "#242424"
DARK_TEXT = "#e8e8e8"
DARK_MUTED = "#888888"
DARK_ACCENT = "#5a9fff"
DARK_ACCENT_TEXT = "#8bb8ff"
DARK_ACCENT_BG = "#1e3a5f"
DARK_BORDER = "0.5px solid rgba(255,255,255,0.1)"
DARK_BORDER_STRONG = "0.5px solid rgba(255,255,255,0.18)"
DARK_CARD_BG = "#2a2a2a"

# Dynamic color tokens based on theme
BG = rx.cond(ThemeState.color_mode == "dark", DARK_BG, LIGHT_BG)
SIDEBAR_BG = rx.cond(ThemeState.color_mode == "dark", DARK_SIDEBAR_BG, LIGHT_SIDEBAR_BG)
PANEL_BG = rx.cond(ThemeState.color_mode == "dark", DARK_PANEL_BG, LIGHT_PANEL_BG)
TEXT = rx.cond(ThemeState.color_mode == "dark", DARK_TEXT, LIGHT_TEXT)
MUTED = rx.cond(ThemeState.color_mode == "dark", DARK_MUTED, LIGHT_MUTED)
ACCENT = rx.cond(ThemeState.color_mode == "dark", DARK_ACCENT, LIGHT_ACCENT)
ACCENT_TEXT = rx.cond(ThemeState.color_mode == "dark", DARK_ACCENT_TEXT, LIGHT_ACCENT_TEXT)
ACCENT_BG = rx.cond(ThemeState.color_mode == "dark", DARK_ACCENT_BG, LIGHT_ACCENT_BG)
BORDER = rx.cond(ThemeState.color_mode == "dark", DARK_BORDER, LIGHT_BORDER)
BORDER_STRONG = rx.cond(ThemeState.color_mode == "dark", DARK_BORDER_STRONG, LIGHT_BORDER_STRONG)
CARD_BG = rx.cond(ThemeState.color_mode == "dark", DARK_CARD_BG, LIGHT_CARD_BG)

TYPE_STYLES = {
    "network": {"bg": "#E6F1FB", "color": "#0C447C", "label": "NW"},
    "git": {"bg": "#EEEDFE", "color": "#3C3489", "label": "GT"},
    "window": {"bg": "#E1F5EE", "color": "#085041", "label": "WN"},
}

NAV_MAIN = [
    ("/", "Home", "layout-dashboard"),
    ("/commands", "Command Vault", "terminal"),
    ("/pdf-merge", "PDF Merge", "file-stack"),
    ("/aptitude", "Aptitude Practice", "brain"),
    ("/aptitude/manage", "Manage Aptitude", "list-checks"),
    ("/quick-math", "Quick Math", "calculator"),
]

NAV_TOOLS = [
    ("/commands", "AI Assistant", "sparkles"),
    ("/commands", "All Commands", "database"),
]


def section_label(title: str) -> rx.Component:
    return rx.text(
        title,
        font_size="10px",
        font_weight="600",
        color=MUTED,
        letter_spacing="0.07em",
        text_transform="uppercase",
        padding="0 8px",
        margin_bottom="5px",
    )


def sidebar_nav_item(
    path: str,
    label: str,
    icon: str,
    active_path: str,
    badge: rx.Var | int | None = None,
) -> rx.Component:
    is_active = active_path == path
    return rx.link(
        rx.hstack(
            rx.icon(icon, size=16),
            rx.text(label, font_size="13.5px"),
            rx.cond(
                badge is not None,
                rx.badge(
                    badge,
                    margin_left="auto",
                    background=ACCENT,
                    color="white",
                    font_size="10px",
                    padding="1px 6px",
                    border_radius="12px",
                ),
                rx.fragment(),
            ),
            spacing="2",
            align="center",
            width="100%",
            padding="8px 10px",
            border_radius="8px",
            background=rx.cond(is_active, ACCENT_BG, "transparent"),
            color=rx.cond(is_active, ACCENT_TEXT, "#5c5b57"),
            _hover={"background": rx.cond(is_active, ACCENT_BG, "rgba(0,0,0,0.04)")},
        ),
        href=path,
        width="100%",
        text_decoration="none",
    )


def theme_toggle_button() -> rx.Component:
    """Theme toggle button for switching between light and dark mode."""
    return rx.icon_button(
        rx.cond(
            ThemeState.color_mode == "dark",
            rx.icon("sun", size=18),
            rx.icon("moon", size=18),
        ),
        on_click=ThemeState.toggle_theme,
        variant="ghost",
        size="2",
        color=MUTED,
        _hover={"color": TEXT},
    )


def sidebar(active_path: str, command_count: rx.Var | int = 0) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.center(
                    rx.icon("shield", size=15, color="white"),
                    width="32px",
                    height="32px",
                    background=ACCENT,
                    border_radius="8px",
                ),
                rx.text("S2B Vault", font_size="15px", font_weight="500", color=TEXT),
                rx.spacer(),
                theme_toggle_button(),
                spacing="2",
                align="center",
                padding="20px 20px 22px",
                width="100%",
            ),
            rx.box(
                section_label("Main"),
                rx.vstack(
                    sidebar_nav_item("/", "Home", "layout-dashboard", active_path),
                    sidebar_nav_item(
                        "/commands",
                        "Command Vault",
                        "terminal",
                        active_path,
                        badge=command_count,
                    ),
                    sidebar_nav_item("/pdf-merge", "PDF Merge", "file-stack", active_path),
                    sidebar_nav_item("/aptitude", "Aptitude Practice", "brain", active_path),
                    sidebar_nav_item(
                        "/aptitude/manage",
                        "Manage Aptitude",
                        "list-checks",
                        active_path,
                    ),
                    sidebar_nav_item("/quick-math", "Quick Math", "calculator", active_path),
                    spacing="1",
                    width="100%",
                    padding="0 12px",
                ),
                width="100%",
                margin_bottom="24px",
            ),
            rx.box(
                section_label("Tools"),
                rx.vstack(
                    *[
                        sidebar_nav_item(path, label, icon, active_path)
                        for path, label, icon in NAV_TOOLS
                    ],
                    spacing="1",
                    width="100%",
                    padding="0 12px",
                ),
                width="100%",
                margin_bottom="24px",
            ),
            rx.spacer(),
            rx.hstack(
                rx.center(
                    rx.text("AI", font_size="11px", font_weight="600", color="#3c3489"),
                    width="30px",
                    height="30px",
                    border_radius="50%",
                    background="#eeedfe",
                ),
                rx.vstack(
                    rx.text("S2B Vault", font_size="13px", font_weight="500", color=TEXT),
                    rx.text("Local tools", font_size="11px", color=MUTED),
                    spacing="0",
                    align="start",
                    flex="1",
                ),
                rx.icon_button(
                    rx.icon("log-out", size=15),
                    on_click=LoginState.logout,
                    variant="ghost",
                    size="1",
                    aria_label="Log out",
                ),
                spacing="2",
                align="center",
                width="100%",
                padding="14px 20px",
                border_top=BORDER,
            ),
            spacing="0",
            width="100%",
            height="100%",
        ),
        width="240px",
        flex_shrink="0",
        background=SIDEBAR_BG,
        border_right=BORDER,
        height="100vh",
        overflow_y="auto",
    )


def page_heading(title: str, subtitle: str) -> rx.Component:
    return rx.box(
        rx.heading(title, font_size="20px", font_weight="500", color=TEXT, margin_bottom="3px"),
        rx.text(subtitle, font_size="13px", color=MUTED, margin_bottom="16px"),
        padding="22px 24px 0",
        width="100%",
    )


def search_input(
    placeholder: str,
    value: rx.Var,
    on_change,
) -> rx.Component:
    return rx.box(
        rx.icon("search", size=16, color=MUTED, position="absolute", left="10px", top="50%", transform="translateY(-50%)"),
        rx.input(
            placeholder=placeholder,
            value=value,
            on_change=on_change,
            width="100%",
            padding="8px 12px 8px 34px",
            font_size="13px",
            border=BORDER_STRONG,
            border_radius="8px",
            background=CARD_BG,
            color=TEXT,
            _focus={"outline": "none", "border_color": ACCENT},
        ),
        position="relative",
        flex="1",
    )


def toolbar_button(label: str, icon: str, on_click=None) -> rx.Component:
    return rx.button(
        rx.hstack(rx.icon(icon, size=15), rx.text(label, font_size="13px"), spacing="1", align="center"),
        on_click=on_click,
        padding="8px 12px",
        font_size="13px",
        color="#5c5b57",
        border=BORDER_STRONG,
        border_radius="8px",
        background=CARD_BG,
        cursor="pointer",
        variant="ghost",
    )


def ui_card(*children, selected: rx.Var | bool = False, on_click=None, padding: str = "18px 12px 14px", **props) -> rx.Component:
    return rx.box(
        *children,
        background=rx.cond(selected, ACCENT_BG, CARD_BG),
        border=rx.cond(selected, f"0.5px solid {ACCENT}", BORDER),
        border_radius="12px",
        padding=padding,
        cursor=rx.cond(on_click is not None, "pointer", "default"),
        on_click=on_click,
        width="100%",
        **props,
    )


def tab_button(label: str, tab_key: str, count: rx.Var | int, active_tab: rx.Var) -> rx.Component:
    is_active = active_tab == tab_key
    return rx.button(
        rx.hstack(
            rx.text(label, font_size="13px"),
            rx.text(
                count,
                font_size="10px",
                color=MUTED,
                background=BG,
                padding="1px 6px",
                border_radius="10px",
            ),
            spacing="1",
            align="center",
        ),
        on_click=lambda: None,  # overridden by parent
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


def section_title(title: str) -> rx.Component:
    return rx.text(
        title,
        font_size="10px",
        font_weight="600",
        text_transform="uppercase",
        letter_spacing="0.07em",
        color=MUTED,
        margin_bottom="10px",
    )


def tag_chip(text: rx.Var | str) -> rx.Component:
    return rx.text(
        text,
        font_size="11px",
        padding="3px 9px",
        border_radius="8px",
        background=BG,
        border=BORDER,
        color="#5c5b57",
    )


def action_button(
    label: str,
    icon: str,
    primary: bool = False,
    on_click=None,
    loading: rx.Var | bool = False,
) -> rx.Component:
    return rx.button(
        rx.hstack(rx.icon(icon, size=14), rx.text(label, font_size="12px", font_weight="500"), spacing="1"),
        on_click=on_click,
        loading=loading,
        padding="7px 14px",
        border_radius="8px",
        background=rx.cond(primary, ACCENT, CARD_BG),
        color=rx.cond(primary, "white", TEXT),
        border=rx.cond(primary, "none", BORDER_STRONG),
        cursor="pointer",
    )


def info_row(icon: str, label: str, content: rx.Component) -> rx.Component:
    return rx.hstack(
        rx.icon(icon, size=15, color=MUTED, margin_top="1px", flex_shrink="0"),
        rx.text(label, font_size="13px", color=MUTED, min_width="62px", flex_shrink="0"),
        rx.box(content, font_size="13px", color=TEXT, flex="1", min_width="0"),
        spacing="2",
        align="start",
        width="100%",
        padding="7px 0",
        border_bottom=BORDER,
    )


def status_dot(connected: rx.Var[bool], label_on: str, label_off: str) -> rx.Component:
    return rx.hstack(
        rx.box(
            width="8px",
            height="8px",
            border_radius="50%",
            background=rx.cond(connected, "#1d9e75", "#b4b2a9"),
        ),
        rx.text(
            rx.cond(connected, label_on, label_off),
            font_size="12px",
            color=MUTED,
        ),
        spacing="2",
        align="center",
    )


def empty_panel(icon: str, message: str) -> rx.Component:
    return rx.center(
        rx.vstack(
            rx.icon(icon, size=36, color=MUTED),
            rx.text(message, font_size="13px", color=MUTED, text_align="center", line_height="1.5"),
            spacing="2",
            align="center",
        ),
        flex="1",
        padding="32px",
    )


def detail_panel(*children) -> rx.Component:
    return rx.box(
        rx.vstack(*children, spacing="0", width="100%", height="100%"),
        width="290px",
        flex_shrink="0",
        background=PANEL_BG,
        border_left=BORDER,
        height="100vh",
        overflow_y="auto",
    )


def app_shell(
    active_path: str,
    title: str,
    subtitle: str,
    main_content: rx.Component,
    right_panel: rx.Component | None = None,
    toolbar: rx.Component | None = None,
    tabs: rx.Component | None = None,
    command_count: rx.Var | int = 0,
    on_mount=None,
) -> rx.Component:
    return rx.box(
        rx.hstack(
            sidebar(active_path, command_count=command_count),
            rx.box(
                rx.vstack(
                    page_heading(title, subtitle),
                    rx.cond(toolbar is not None, toolbar, rx.fragment()),
                    rx.cond(tabs is not None, tabs, rx.fragment()),
                    rx.box(
                        main_content,
                        flex="1",
                        overflow_y="auto",
                        padding="18px 24px 24px",
                        width="100%",
                    ),
                    spacing="0",
                    width="100%",
                    height="100vh",
                    overflow="hidden",
                ),
                flex="1",
                display="flex",
                flex_direction="column",
                min_width="0",
                background=BG,
            ),
            rx.cond(right_panel is not None, right_panel, rx.fragment()),
            spacing="0",
            align="start",
            width="100%",
            height="100vh",
            overflow="hidden",
        ),
        font_family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
        background=BG,
        color=TEXT,
        width="100%",
        height="100vh",
        on_mount=on_mount,
    )


# Legacy helpers kept for gradual migration
def page_header(title: str, subtitle: str) -> rx.Component:
    return page_heading(title, subtitle)


def page_layout(*children: rx.Component, max_width: str = "1100px") -> rx.Component:
    return app_shell(
        active_path="/",
        title="S2B Vault",
        subtitle="Command & document tools",
        main_content=rx.vstack(*children, spacing="4", width="100%"),
    )


def type_avatar(cmd_type: rx.Var) -> rx.Component:
    """Colored circle avatar keyed by command type."""
    return rx.cond(
        cmd_type == "network",
        rx.center(
            rx.text("NW", font_size="16px", font_weight="600", color="#0C447C"),
            width="50px",
            height="50px",
            border_radius="50%",
            background="#E6F1FB",
        ),
        rx.cond(
            cmd_type == "git",
            rx.center(
                rx.text("GT", font_size="16px", font_weight="600", color="#3C3489"),
                width="50px",
                height="50px",
                border_radius="50%",
                background="#EEEDFE",
            ),
            rx.center(
                rx.text("WN", font_size="16px", font_weight="600", color="#085041"),
                width="50px",
                height="50px",
                border_radius="50%",
                background="#E1F5EE",
            ),
        ),
    )
