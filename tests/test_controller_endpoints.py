import os
import unittest
from unittest import mock

from RestAPP.controller_endpoints import basic_auth, rest_base_url


class ControllerEndpointTests(unittest.TestCase):
    def test_default_and_environment_base_urls_are_normalized(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(
                rest_base_url("TEST_CONTROLLER_BASE", "http://127.0.0.1:8080/"),
                "http://127.0.0.1:8080",
            )
        with mock.patch.dict(
            os.environ,
            {"TEST_CONTROLLER_BASE": "https://controller.example:8443/"},
            clear=True,
        ):
            self.assertEqual(
                rest_base_url("TEST_CONTROLLER_BASE", "http://unused"),
                "https://controller.example:8443",
            )

    def test_base_url_rejects_relative_or_path_values(self):
        for value in ("controller:8080", "http://controller:8080/api"):
            with self.subTest(value=value), mock.patch.dict(
                os.environ, {"TEST_CONTROLLER_BASE": value}, clear=True
            ):
                with self.assertRaises(ValueError):
                    rest_base_url("TEST_CONTROLLER_BASE", "http://unused")

    def test_basic_auth_uses_environment_without_persisting_it(self):
        with mock.patch.dict(
            os.environ, {"TEST_CONTROLLER_AUTH": "alice:secret"}, clear=True
        ):
            self.assertEqual(
                basic_auth("TEST_CONTROLLER_AUTH", "default", "default"),
                ("alice", "secret"),
            )

    def test_basic_auth_rejects_malformed_value(self):
        with mock.patch.dict(
            os.environ, {"TEST_CONTROLLER_AUTH": "missing-separator"}, clear=True
        ):
            with self.assertRaises(ValueError):
                basic_auth("TEST_CONTROLLER_AUTH", "default", "default")


if __name__ == "__main__":
    unittest.main()
