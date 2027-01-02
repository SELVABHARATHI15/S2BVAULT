"""Short-lived server-side admin authorization for protected aptitude changes."""

import hmac
import os
import time

from dotenv import load_dotenv

load_dotenv()

ADMIN_SESSION_SECONDS = 15 * 60
ADMIN_LOCKOUT_SECONDS = 60
MAX_ADMIN_FAILURES = 5
_authorized_until: dict[str, float] = {}
_failed_attempts: dict[str, tuple[int, float]] = {}


def authorize_admin(session_id: str, pin: str) -> str:
    configured_pin = os.getenv("ADMIN_PIN", "")
    if not configured_pin.strip():
        _authorized_until.pop(session_id, None)
        return "Admin changes are disabled: ADMIN_PIN is not configured."
    attempts, locked_until = _failed_attempts.get(session_id, (0, 0.0))
    remaining = locked_until - time.monotonic()
    if remaining > 0:
        return f"Too many failed admin PIN attempts. Try again in {int(remaining) + 1} seconds."
    if not hmac.compare_digest(pin.encode("utf-8"), configured_pin.encode("utf-8")):
        _authorized_until.pop(session_id, None)
        attempts += 1
        locked_until = (
            time.monotonic() + ADMIN_LOCKOUT_SECONDS
            if attempts >= MAX_ADMIN_FAILURES
            else 0.0
        )
        _failed_attempts[session_id] = (
            0 if locked_until else attempts,
            locked_until,
        )
        if locked_until:
            return "Too many failed admin PIN attempts. Try again in 60 seconds."
        return "Incorrect admin PIN."
    _failed_attempts.pop(session_id, None)
    _authorized_until[session_id] = time.monotonic() + ADMIN_SESSION_SECONDS
    return "Admin access enabled for 15 minutes."


def is_admin_authorized(session_id: str) -> bool:
    expires_at = _authorized_until.get(session_id, 0.0)
    if expires_at <= time.monotonic():
        _authorized_until.pop(session_id, None)
        return False
    return True


def revoke_admin(session_id: str) -> None:
    _authorized_until.pop(session_id, None)
    _failed_attempts.pop(session_id, None)
