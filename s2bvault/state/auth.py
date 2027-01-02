"""Single-password authentication state."""

import hmac
import os
import time

from dotenv import load_dotenv
import reflex as rx

from s2bvault.services.admin_access import revoke_admin

load_dotenv()


def require_app_password() -> str:
    password = os.getenv("APP_PASSWORD")
    if password is None or not password.strip():
        raise RuntimeError("APP_PASSWORD is required; refusing to start.")
    return password


APP_PASSWORD = require_app_password()
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_SECONDS = 30
_failed_attempts: dict[str, tuple[int, float]] = {}


class LoginState(rx.State):
    authenticated: bool = False
    password_input: str = ""
    login_message: str = ""

    def _session_key(self) -> str:
        return str(getattr(self.router.session, "client_token", "single-session"))

    @rx.event
    def set_password_input(self, value: str):
        self.password_input = value

    @rx.event
    def login(self):
        key = self._session_key()
        attempts, until = _failed_attempts.get(key, (0, 0.0))
        remaining = until - time.monotonic()
        if remaining > 0:
            self.login_message = f"Too many failed attempts. Try again in {int(remaining) + 1} seconds."
            return

        if hmac.compare_digest(
            self.password_input.encode("utf-8"),
            APP_PASSWORD.encode("utf-8"),
        ):
            _failed_attempts[key] = (0, 0.0)
            self.authenticated = True
            self.password_input = ""
            self.login_message = ""
            return rx.redirect("/")

        attempts += 1
        until = time.monotonic() + LOCKOUT_SECONDS if attempts >= MAX_FAILED_ATTEMPTS else 0.0
        _failed_attempts[key] = (attempts if attempts < MAX_FAILED_ATTEMPTS else 0, until)
        self.password_input = ""
        self.login_message = (
            "Too many failed attempts." if until
            else "Invalid password."
        )

    @rx.event
    def logout(self):
        revoke_admin(self._session_key())
        self.authenticated = False
        self.password_input = ""
        self.login_message = ""
        return rx.redirect("/login")

    @rx.event
    def require_login(self):
        if not self.authenticated:
            return rx.redirect("/login")


async def is_authenticated(state: rx.State) -> bool:
    auth = await state.get_state(LoginState)
    return bool(auth.authenticated)
