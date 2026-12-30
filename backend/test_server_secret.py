"""
Tests for app._load_server_secret(): the optional TELL_HMAC_SECRET
environment variable that lets the session-binding HMAC key survive a
process restart, instead of always being a fresh os.urandom(32) that
resets every time the backend restarts (see README §17 Security and
MODEL_CARD.md's "Caveats and recommendations").
"""

import importlib
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as app_module  # noqa: E402


class LoadServerSecretTest(unittest.TestCase):
    def setUp(self):
        self._original = os.environ.get("TELL_HMAC_SECRET")

    def tearDown(self):
        if self._original is None:
            os.environ.pop("TELL_HMAC_SECRET", None)
        else:
            os.environ["TELL_HMAC_SECRET"] = self._original

    def test_no_env_var_falls_back_to_random_32_bytes(self):
        os.environ.pop("TELL_HMAC_SECRET", None)
        secret = app_module._load_server_secret()
        self.assertEqual(len(secret), 32)
        self.assertIsInstance(secret, bytes)

    def test_valid_hex_env_var_is_used_verbatim(self):
        raw = os.urandom(32)
        os.environ["TELL_HMAC_SECRET"] = raw.hex()
        secret = app_module._load_server_secret()
        self.assertEqual(secret, raw)

    def test_invalid_hex_env_var_raises_a_clear_error(self):
        os.environ["TELL_HMAC_SECRET"] = "not-valid-hex!!"
        with self.assertRaises(RuntimeError):
            app_module._load_server_secret()

    def test_too_short_hex_env_var_raises_a_clear_error(self):
        os.environ["TELL_HMAC_SECRET"] = os.urandom(8).hex()  # 8 bytes, need >=32
        with self.assertRaises(RuntimeError):
            app_module._load_server_secret()

    def test_module_level_secret_still_imports_cleanly_without_env_var(self):
        # Proves the module-level `_SERVER_SECRET = _load_server_secret()`
        # line at import time doesn't blow up in the common (no env var
        # set) case -- re-import under a clean environment to check this
        # independent of whatever TELL_HMAC_SECRET is set to in CI.
        os.environ.pop("TELL_HMAC_SECRET", None)
        importlib.reload(app_module)
        self.assertEqual(len(app_module._SERVER_SECRET), 32)


if __name__ == "__main__":
    unittest.main(verbosity=2)
