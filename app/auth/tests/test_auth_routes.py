from fastapi import status

from app.tests import MedChainAPITestCase


class TestAuthRoutes(MedChainAPITestCase):

    def test_signup_success(self):
        payload = {
            "username": "testuser",
            "email": "test@test.com",
            "password": "password123",
        }
        response = self.test_client.post("/api/v1/auth/signup", json=payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue("uid" in response.json() or "message" in response.json())

    def test_login_failure(self):
        payload = {"email": "wrong@test.com", "password": "wrongpassword"}
        response = self.test_client.post("/api/v1/auth/login", json=payload)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_without_authorization(self):
        response = self.test_client.post("/api/v1/auth/logout")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
