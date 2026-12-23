from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, mock
from uuid import uuid4

from fastapi import HTTPException

from app.dependencies import (
    verify_doctor_records_access,
    verify_patient_access,
    verify_patient_records_access,
    verify_record_access,
)


class TestAccess(IsolatedAsyncioTestCase):

    def setUp(self):
        super().setUp()
        self.owner = uuid4()
        self.service = self.enterContext(
            mock.patch("app.dependencies.MedicalRecordService")
        ).return_value
        self.service.get_medical_record.return_value = SimpleNamespace(
            patient_id=self.owner, doctor_id="doctor"
        )

    async def test_owner_and_admin_access(self):
        """Permite o titular e o administrador, mas rejeita terceiros."""
        for verify, identifier in (
            (verify_doctor_records_access, str(self.owner)),
            (verify_patient_access, self.owner),
            (verify_patient_records_access, self.owner),
        ):
            with self.subTest(verify=verify.__name__):
                self.assertTrue(await verify(identifier, {"user_uid": str(self.owner)}))
                self.assertTrue(await verify(identifier, {"role": ["admin"]}))
                with self.assertRaises(HTTPException) as error:
                    await verify(identifier, {"user_uid": str(uuid4())})
                self.assertEqual(error.exception.status_code, 403)

    async def test_record_access(self):
        """Permite o acesso ao prontuário pelo médico, paciente e administrador."""
        for token in (
            {"role": ["admin"]},
            {"user_uid": str(self.owner)},
            {"user_uid": "doctor"},
        ):
            with self.subTest(token=token):
                self.assertTrue(await verify_record_access(1, token))

    async def test_unrelated_user(self):
        with self.assertRaises(HTTPException) as error:
            await verify_record_access(1, {"user_uid": "other"})
        self.assertEqual(error.exception.status_code, 403)

    async def test_missing_record(self):
        self.service.get_medical_record.return_value = None
        with self.assertRaises(HTTPException) as error:
            await verify_record_access(1, {"role": ["admin"]})
        self.assertEqual(error.exception.status_code, 404)
