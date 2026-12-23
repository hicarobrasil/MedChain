from fastapi import status

from app.auth.tests import factories
from app.tests import MedChainAPITestCase


class TestAuthLogin(MedChainAPITestCase):

    def test_login_success(self):
        factories.create_user(self.db_session)
        payload = {"email": "login@test.com", "password": "password123"}
        response = self.test_client.post("/api/v1/auth/login", json=payload)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access_token", response.json())

    def test_refresh_without_authorization(self):
        """Rejeita a renovação sem credenciais no cabeçalho."""
        response = self.test_client.post("/api/v1/auth/refresh-token")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
