from app.auth.tests import factories
from app.auth.utils import create_url_safe_token, verify_password
from app.tests import MedChainAPITestCase


class TestAccount(MedChainAPITestCase):
    def setUp(self):
        super().setUp()
        self.user = factories.create_user(self.db_session)
        self.payload = {
            "new_password": "nova-senha",
            "confirm_new_password": "nova-senha",
        }
        self.token = create_url_safe_token(
            {"email": self.user.email, "type": "password_reset"}
        )

    def test_verify_account(self):
        token = create_url_safe_token({"email": self.user.email})
        url = f"/api/v1/auth/verify/{token}"
        self.assertFalse(self.user.is_verified)
        self.assertEqual(self.test_client.get(url).status_code, 200)
        self.db_session.refresh(self.user)
        self.assertTrue(self.user.is_verified)
        self.assertEqual(self.test_client.get(url).status_code, 200)

    def test_invalid_verification(self):
        for token, expected in (
            ("invalid", 401),
            (create_url_safe_token({}), 401),
            (create_url_safe_token({"email": "other@example.org"}), 404),
        ):
            with self.subTest(expected=expected):
                self.assertEqual(
                    self.test_client.get(f"/api/v1/auth/verify/{token}").status_code,
                    expected,
                )
        self.assertFalse(self.user.is_verified)

    def test_request_does_not_disclose_account(self):
        url = "/api/v1/auth/reset-password-request"
        known = self.test_client.post(url, json={"email": self.user.email})
        unknown = self.test_client.post(url, json={"email": "other@example.org"})
        self.assertEqual(known.status_code, 200)
        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(known.json(), unknown.json())

    def test_password_reset(self):
        response = self.test_client.post(
            f"/api/v1/auth/reset-password/{self.token}", json=self.payload
        )
        self.assertEqual(response.status_code, 200)
        self.db_session.refresh(self.user)
        self.assertTrue(
            verify_password(self.payload["new_password"], self.user.password_hash)
        )
        self.assertFalse(verify_password("password123", self.user.password_hash))

    def test_invalid_reset(self):
        original = self.user.password_hash
        for token, expected in (
            ("invalid", 401),
            (create_url_safe_token({"email": self.user.email}), 401),
            (
                create_url_safe_token(
                    {"email": "other@example.org", "type": "password_reset"}
                ),
                404,
            ),
        ):
            with self.subTest(expected=expected):
                response = self.test_client.post(
                    f"/api/v1/auth/reset-password/{token}", json=self.payload
                )
                self.assertEqual(response.status_code, expected)
        self.payload["confirm_new_password"] = "outra-senha"
        response = self.test_client.post(
            f"/api/v1/auth/reset-password/{self.token}", json=self.payload
        )
        self.assertEqual(response.status_code, 400)
        self.db_session.refresh(self.user)
        self.assertEqual(self.user.password_hash, original)
