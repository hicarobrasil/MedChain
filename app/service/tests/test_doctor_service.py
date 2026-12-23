from unittest import TestCase
from unittest.mock import MagicMock

from fastapi import HTTPException

from app.models.doctor import SpecialtyEnum
from app.models.user import StatusEnum
from app.service.doctor_record_service import DoctorService


class TestDoctorService(TestCase):

    def setUp(self):
        super().setUp()
        self.db_session = MagicMock()
        self.doctor_service = DoctorService(self.db_session)

    def test_create_doctor_success(self):
        data = {
            "crm": "12345",
            "specialty": SpecialtyEnum.CARDIOLOGY.value,
            "status": StatusEnum.ACTIVE.value,
            "user_id": 1,
        }
        doctor = self.doctor_service.create_doctor(data)
        self.assertEqual(doctor.CRM, "12345")
        self.db_session.add.assert_called_once()
        self.db_session.commit.assert_called_once()

    def test_create_doctor_invalid_specialty(self):
        data = {"crm": "12345", "specialty": 999, "user_id": 1}
        with self.assertRaises(HTTPException) as excinfo:
            self.doctor_service.create_doctor(data)
        self.assertEqual(excinfo.exception.status_code, 400)
