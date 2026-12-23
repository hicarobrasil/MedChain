from hashlib import sha256
from unittest import mock

from app.tests import AdminAPITestCase


class MedicalRecordAPITestCase(AdminAPITestCase):
    def setUp(self):
        super().setUp()
        self.enterContext(
            mock.patch(
                "app.medical_record.views.get_settings",
                return_value=mock.Mock(ENABLE_BLOCKCHAIN=True),
            )
        )
        self.storage = self.enterContext(
            mock.patch("app.medical_record.views.SolanaHashStorage")
        ).return_value
        self.storage.hash_file.side_effect = lambda data: sha256(data).hexdigest()
        self.storage.get_balance.return_value = 1
        self.storage.store_file_hash.return_value = "test-transaction"
        self.storage.verify_file.return_value = True

    def assert_record_integrity(self, public_id):
        """A verificação deve reconstruir os mesmos dados enviados na criação."""
        result = self.test_client.post(f"/api/v1/medical-records/{public_id}/verify/")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["status"], "valid")
        self.assertTrue(result.json()["valid"])
        self.assertEqual(self.storage.hash_file.call_count, 2)
        created, verified = self.storage.hash_file.call_args_list
        self.assertEqual(created.args, verified.args)
