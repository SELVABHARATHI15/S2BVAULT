import os
import unittest
from unittest.mock import patch

from s2bvault.services.admin_access import (
    authorize_admin,
    is_admin_authorized,
    revoke_admin,
)


class AdminAccessTests(unittest.TestCase):
    def test_access_requires_configured_pin_and_is_revoked(self):
        session_id = "admin-test-session"
        with patch.dict(os.environ, {"ADMIN_PIN": ""}):
            message = authorize_admin(session_id, "anything")
        self.assertIn("not configured", message)
        self.assertFalse(is_admin_authorized(session_id))

        with patch.dict(os.environ, {"ADMIN_PIN": "correct-pin"}):
            message = authorize_admin(session_id, "correct-pin")
        self.assertIn("enabled", message)
        self.assertTrue(is_admin_authorized(session_id))
        revoke_admin(session_id)
        self.assertFalse(is_admin_authorized(session_id))


if __name__ == "__main__":
    unittest.main()
