import unittest
from unittest.mock import MagicMock
from urllib.error import HTTPError, URLError

from scripts.check_wakatime_auth import check_access


class WakaTimeAuthTests(unittest.TestCase):
    def test_success_and_pending_stats(self):
        for status in (200, 202):
            opener = MagicMock()
            opener.return_value.__enter__.return_value.status = status
            check_access("test-oauth-token", opener)
            request = opener.call_args.args[0]
            self.assertEqual(request.get_header("Authorization"), "Bearer test-oauth-token")
            self.assertNotIn("test-oauth-token", request.full_url)
            self.assertEqual(opener.call_args.kwargs["timeout"], 30)

    def test_missing_secret_never_requests(self):
        opener = MagicMock()
        with self.assertRaisesRegex(RuntimeError, "secret is missing"):
            check_access("", opener)
        opener.assert_not_called()

    def test_rejected_credentials_explain_migration_without_leaking(self):
        for status in (401, 403):
            opener = MagicMock(side_effect=HTTPError("secret-url", status, "secret-body", {}, None))
            with self.assertRaisesRegex(RuntimeError, "personal OAuth token") as caught:
                check_access("secret-token", opener)
            self.assertNotIn("secret-", str(caught.exception))

    def test_service_and_network_failures_are_not_reported_as_auth_failures(self):
        for error in (HTTPError("secret-url", 429, "secret-body", {}, None), URLError("secret-url"), TimeoutError()):
            with self.assertRaisesRegex(RuntimeError, "preflight failed") as caught:
                check_access("secret-token", MagicMock(side_effect=error))
            self.assertNotIn("secret-", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
