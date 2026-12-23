from unittest import IsolatedAsyncioTestCase

from fastapi import HTTPException

from app.auth import AnonymousUser, UserRole, get_user
from app.auth.utils import create_access_token


class TestSession(IsolatedAsyncioTestCase):
    async def test_authenticated_user(self):
        user = {"email": "doctor@example.org", "role": "doctor", "user_uid": "123"}
        token = create_access_token(user)
        session = await get_user(f"Bearer {token}")
        self.assertTrue(session.is_authenticated)
        self.assertEqual(session.role, UserRole.DOCTOR)
        self.assertEqual(session.uuid, user["user_uid"])
        self.assertEqual(session.token, token)

    async def test_empty_header(self):
        for header in (None, "Bearer "):
            with self.assertRaises(HTTPException) as error:
                await get_user(header)
            self.assertEqual(error.exception.status_code, 401)

    def test_anonymous_user(self):
        user = AnonymousUser()
        self.assertFalse(user.is_authenticated)
        self.assertIsNone(user.role)
