"""Testes unitários do roteador legado, que não é montado em app.main."""

from unittest import IsolatedAsyncioTestCase, mock
from uuid import uuid4

from fastapi import HTTPException

from app.views import medical_record_api as api


class TestLegacyRecords(IsolatedAsyncioTestCase):
    def setUp(self):
        super().setUp()
        service = self.enterContext(
            mock.patch.object(api, "MedicalRecordService", autospec=True)
        )
        self.service = service.return_value
        self.db = mock.Mock()
        self.patient = uuid4()
        self.doctor = uuid4()

    async def test_create_record(self):
        for medications, expected in (
            ('["A","B"]', ["A", "B"]),
            ("A, , B", ["A", "B"]),
            ("", []),
        ):
            with self.subTest(medications=medications):
                result = await api.create_medical_record(
                    str(self.patient),
                    str(self.doctor),
                    "Exame",
                    medications,
                    None,
                    self.db,
                )
                self.assertIs(result, self.service.create_medical_record.return_value)
                self.service.create_medical_record.assert_called_with(
                    dict(
                        patient_id=self.patient,
                        doctor_id=self.doctor,
                        description="Exame",
                        medications=expected,
                    ),
                    None,
                )

    async def test_service_failure(self):
        self.service.create_medical_record.side_effect = RuntimeError("unavailable")
        with self.assertRaises(HTTPException) as error:
            await api.create_medical_record(
                str(self.patient), str(self.doctor), "Exame", "[]", None, self.db
            )
        self.assertEqual(error.exception.status_code, 500)

    async def test_get_record(self):
        self.service.get_medical_record.return_value = {"id": 12}
        self.assertEqual(await api.get_medical_record(12, self.db), {"id": 12})
        self.service.get_medical_record.assert_called_once_with(12)
        self.service.get_medical_record.return_value = None
        with self.assertRaises(HTTPException) as error:
            await api.get_medical_record(13, self.db)
        self.assertEqual(error.exception.status_code, 404)

    async def test_pagination(self):
        self.service.get_all_medical_records.return_value = [{"id": 11}]
        result = await api.list_medical_records(skip=10, limit=1, db=self.db)
        self.assertEqual(result, [{"id": 11}])
        self.service.get_all_medical_records.assert_called_once_with(skip=10, limit=1)

    async def test_invalid_identifiers(self):
        for view in (api.get_patient_medical_records, api.get_doctor_medical_records):
            with self.subTest(view=view.__name__), self.assertRaises(
                HTTPException
            ) as error:
                await view("invalid", self.db)
            self.assertEqual(error.exception.status_code, 400)
