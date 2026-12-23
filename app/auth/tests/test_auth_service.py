from unittest.mock import MagicMock, patch

from jwt import ExpiredSignatureError

from app.auth.schemas import UserCreateModel
from app.auth.service import SessionDataSource, UserTokenService
from app.models.login_record import User
from app.tests import MedChainDatabaseTestCase


class TestAuthService(MedChainDatabaseTestCase):

    def setUp(self):
        super().setUp()
        self.user_service = UserTokenService()

    def test_session_data_source_get_token_success(self):
        self.enterContext(
            patch(
                "app.auth.service.decode_jwt", lambda token: {"email": "test@test.com"}
            )
        )
        token_data = SessionDataSource.get_token("valid_token")
        self.assertEqual(token_data["email"], "test@test.com")

    def test_session_data_source_get_token_expired(self):
        self.enterContext(
            patch(
                "app.auth.service.decode_jwt",
                MagicMock(side_effect=ExpiredSignatureError),
            )
        )
        with self.assertRaises(ExpiredSignatureError):
            SessionDataSource.get_token("expired_token")

    def test_user_token_service_get_user_by_email(self):
        mock_user = User(email="test@test.com")
        self.db_session.query = MagicMock()
        self.db_session.query.return_value.filter.return_value.first.return_value = (
            mock_user
        )
        user = self.user_service.get_user_by_email("test@test.com", self.db_session)
        self.assertEqual(user.email, "test@test.com")

    def test_user_token_service_user_exists(self):
        self.user_service.get_user_by_email = MagicMock(
            return_value=User(email="test@test.com")
        )
        self.assertIs(
            self.user_service.user_exists("test@test.com", self.db_session), True
        )
        self.user_service.get_user_by_email.return_value = None
        self.assertIs(
            self.user_service.user_exists("nonexistent@test.com", self.db_session),
            False,
        )

    @patch("app.auth.service.generate_passwd_hash")
    def test_create_user(self, mock_hash):
        mock_hash.return_value = "hashed_pw"
        user_data = UserCreateModel(
            email="new@test.com", password="password", username="newuser"
        )
        self.db_session.add = MagicMock()
        self.db_session.commit = MagicMock()
        self.db_session.refresh = MagicMock()
        new_user = self.user_service.create_user(user_data, self.db_session)
        self.assertEqual(new_user.email, "new@test.com")
        self.assertEqual(new_user.password_hash, "hashed_pw")
        self.db_session.add.assert_called_once()
        self.db_session.commit.assert_called_once()
