from unittest import TestCase

from app.auth.utils import check_password, generate_passwd_hash, verify_password


class TestPassword(TestCase):

    def test_password_verification(self):
        password = "senha-de-teste"
        encoded = generate_passwd_hash(password)
        self.assertNotEqual(encoded, password)
        self.assertTrue(verify_password(password, encoded))
        self.assertTrue(check_password(encoded, password))
        self.assertFalse(verify_password("outra-senha", encoded))
