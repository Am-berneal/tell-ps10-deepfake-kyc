import unittest

from session_binding import bind_session, generate_nonce, verify_binding


class TestSessionBinding(unittest.TestCase):
    def test_nonces_are_unique(self):
        nonces = {generate_nonce() for _ in range(1000)}
        self.assertEqual(len(nonces), 1000)

    def test_correct_tag_verifies(self):
        secret = b"server-only-secret"
        nonce = generate_nonce()
        tag = bind_session(nonce, secret)
        self.assertTrue(verify_binding(nonce, tag, secret))

    def test_tampered_tag_fails(self):
        secret = b"server-only-secret"
        nonce = generate_nonce()
        tag = bind_session(nonce, secret)
        tampered = ("0" if tag[0] != "0" else "1") + tag[1:]
        self.assertFalse(verify_binding(nonce, tampered, secret))

    def test_wrong_secret_fails(self):
        nonce = generate_nonce()
        tag = bind_session(nonce, b"real-secret")
        self.assertFalse(verify_binding(nonce, tag, b"wrong-secret"))

    def test_tag_for_different_nonce_fails(self):
        secret = b"server-only-secret"
        nonce_a = generate_nonce()
        nonce_b = generate_nonce()
        tag_a = bind_session(nonce_a, secret)
        self.assertFalse(verify_binding(nonce_b, tag_a, secret))


if __name__ == "__main__":
    unittest.main()
