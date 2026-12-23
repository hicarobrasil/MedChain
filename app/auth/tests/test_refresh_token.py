from unittest import mock

from app.auth.utils import create_access_token, decode_token
from app.settings import settings
from app.tests import MedChainAPITestCase


class TestRefreshToken(MedChainAPITestCase):
    def setUp(self):
        super().setUp()
        self.user = {
            "email": "patient@example.org",
            "user_uid": "123",
            "role": "patient",
        }
        self.token = create_access_token(
            self.user,
            refresh=True,
            expiry_seconds=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        )
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.blacklist = self.enterContext(
            mock.patch(
                "app.auth.dependencies.redis_client.is_token_blacklisted",
                return_value=False,
            )
        )
        self.enterContext(
            mock.patch(
                "app.auth.dependencies.get_session",
                side_effect=lambda: iter([self.db_session]),
            )
        )
        self.lookup = self.enterContext(
            mock.patch("app.auth.dependencies.user_service.get_user_by_email")
        )
        self.lookup.return_value.is_verified = True

    def test_refresh_token(self):
        """Gera um token de acesso para o mesmo usuário verificado."""
        response = self.test_client.post(
            "/api/v1/auth/refresh-token", headers=self.headers
        )
        self.assertEqual(response.status_code, 200)
        claims = decode_token(response.json()["access_token"])
        self.assertEqual(claims["user"], self.user)
        self.assertFalse(claims["refresh"])
        self.lookup.assert_called_once_with(self.user["email"], self.db_session)

    def test_revoked_token(self):
        """Rejeita um token revogado antes de consultar o usuário."""
        self.blacklist.return_value = True
        response = self.test_client.post(
            "/api/v1/auth/refresh-token", headers=self.headers
        )
        self.assertEqual(response.status_code, 401)
        self.blacklist.assert_called_once_with(decode_token(self.token)["jti"])
        self.lookup.assert_not_called()

    def test_short_lived_refresh_token(self):
        """Aceita um token válido mesmo quando falta menos de uma hora."""
        token = create_access_token(self.user, refresh=True, expiry_seconds=600)
        response = self.test_client.post(
            "/api/v1/auth/refresh-token", headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(response.status_code, 200)

    def test_expired_refresh_token(self):
        token = create_access_token(self.user, refresh=True, expiry_seconds=-60)
        response = self.test_client.post(
            "/api/v1/auth/refresh-token", headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(response.status_code, 401)
        self.lookup.assert_not_called()

    def test_access_token_cannot_refresh(self):
        token = create_access_token(self.user)
        response = self.test_client.post(
            "/api/v1/auth/refresh-token", headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(response.status_code, 401)

    def test_logout_blacklist_ttl(self):
        """Mantém a revogação até o instante de expiração do token."""
        token = create_access_token(self.user, expiry_seconds=600)
        claims = decode_token(token)
        with mock.patch(
            "app.auth.routes.time", return_value=claims["exp"] - 500
        ), mock.patch("app.auth.routes.redis_client.add_token_to_blacklist") as revoke:
            response = self.test_client.post(
                "/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"}
            )
        self.assertEqual(response.status_code, 200)
        revoke.assert_called_once_with(claims["jti"], 500)

    def test_missing_account(self):
        self.lookup.return_value = None
        response = self.test_client.post(
            "/api/v1/auth/refresh-token", headers=self.headers
        )
        self.assertEqual(response.status_code, 404)

    def test_unverified_account(self):
        self.lookup.return_value.is_verified = False
        response = self.test_client.post(
            "/api/v1/auth/refresh-token", headers=self.headers
        )
        self.assertEqual(response.status_code, 403)

    def test_invalid_authorization(self):
        for token in ('"invalid"', "invalid"):
            response = self.test_client.post(
                "/api/v1/auth/refresh-token",
                headers={"Authorization": f"Bearer {token}"},
            )
            self.assertEqual(response.status_code, 401)
        self.lookup.assert_not_called()

    def test_refresh_token_cannot_access_profile(self):
        response = self.test_client.get("/api/v1/auth/me", headers=self.headers)
        self.assertEqual(response.status_code, 401)
