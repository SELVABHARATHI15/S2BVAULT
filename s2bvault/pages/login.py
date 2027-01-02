"""Single-password login page."""

import reflex as rx

from s2bvault.state.auth import LoginState
from s2bvault.state.theme import ThemeState


def login_page() -> rx.Component:
    return rx.center(
        rx.card(
            rx.vstack(
                rx.heading("S2B Vault", size="6"),
                rx.text("Enter the application password.", color=rx.color("gray", 11)),
                rx.input(
                    placeholder="Password",
                    type="password",
                    value=LoginState.password_input,
                    on_change=LoginState.set_password_input,
                    width="100%",
                ),
                rx.cond(
                    LoginState.login_message != "",
                    rx.callout(
                        LoginState.login_message,
                        icon="triangle_alert",
                        color_scheme="red",
                        size="1",
                    ),
                ),
                rx.button(
                    "Sign in",
                    on_click=LoginState.login,
                    width="100%",
                ),
                spacing="4",
                width="100%",
            ),
            width="360px",
        ),
        width="100%",
        height="100vh",
        on_mount=[ThemeState.load_theme_from_storage],
    )
