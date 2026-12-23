from fastapi import status

from app.auth.utils import make_password
from app.models.login_record import User
from app.tests import MedChainAPITestCase


class TestAuthErrorScenarios(MedChainAPITestCase):

    def test_signup_email_exists(self):
        hashed_password = make_password("hash")
        user = User(
            username="existinguser",
            email="exist@test.com",
            password_hash=hashed_password,
            role="user",
        )
        self.db_session.add(user)
        self.db_session.commit()
        payload = {
            "username": "newuser",
            "email": "exist@test.com",
            "password": "password123",
        }
        response = self.test_client.post("/api/v1/auth/signup", json=payload)
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("detail", response.json())

    def test_login_invalid_password(self):
        hashed_password = make_password("correctpassword")
        user = User(
            username="loginuser",
            email="login_fail@test.com",
            password_hash=hashed_password,
            role="user",
        )
        self.db_session.add(user)
        self.db_session.commit()
        payload = {"email": "login_fail@test.com", "password": "wrongpassword"}
        response = self.test_client.post("/api/v1/auth/login", json=payload)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
