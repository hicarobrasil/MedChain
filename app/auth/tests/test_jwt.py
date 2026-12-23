from unittest import TestCase

import jwt

from app.auth.utils import (
    create_access_token,
    create_url_safe_token,
    decode_token,
    decode_url_safe_token,
)


class TestJwt(TestCase):

    def test_access_token_claims(self):
        self.check_claims(False)

    def test_refresh_token_claims(self):
        self.check_claims(True)

    def check_claims(self, refresh):
        user = {"email": "test@example.com", "user_uid": "123", "role": "doctor"}
        claims = decode_token(create_access_token(user, refresh=refresh))
        self.assertEqual(claims["user"], user)
        self.assertEqual(claims["sub"], user["user_uid"])
        self.assertEqual(claims["profile_role_group_active"], user["role"])
        self.assertIs(claims["refresh"], refresh)
        self.assertNotEqual(
            claims["jti"], decode_token(create_access_token(user))["jti"]
        )

    def test_expired_token(self):
        with self.assertRaises(jwt.ExpiredSignatureError):
            decode_token(create_access_token({}, expiry_seconds=-60))

    def test_link_token(self):
        token = create_url_safe_token({"email": "test@example.com"})
        self.assertEqual(decode_url_safe_token(token)["email"], "test@example.com")
        self.assertIs(decode_url_safe_token("invalid"), None)
