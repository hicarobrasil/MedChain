import uuid

from fastapi import HTTPException

from app.models.doctor import DoctorModel, SpecialtyEnum
from app.service.doctor_record_service import DoctorService
from app.tests import MedChainDatabaseTestCase


class TestDoctorService(MedChainDatabaseTestCase):

    def setUp(self):
        super().setUp()
        self.doctor_service = DoctorService(self.db_session)

    def test_create_doctor_success(self):
        data = {
            "crm": "12345",
            "specialty": "CARDIOLOGY",
            "status": "ACTIVE",
            "user_id": 1,
        }
        doctor = self.doctor_service.create_doctor(data)
        self.assertEqual(doctor.CRM, "12345")
        self.assertEqual(doctor.specialty, SpecialtyEnum.CARDIOLOGY)
        self.assertIsNot(doctor.id, None)

    def test_create_doctor_invalid_specialty(self):
        data = {
            "crm": "12345",
            "specialty": "INVALID",
            "status": "ACTIVE",
            "user_id": 1,
        }
        with self.assertRaises(HTTPException) as excinfo:
            self.doctor_service.create_doctor(data)
        self.assertEqual(excinfo.exception.status_code, 400)

    def test_get_doctor_by_uid_success(self):
        doctor = DoctorModel(CRM="12345", specialty=SpecialtyEnum.CARDIOLOGY, user_id=1)
        self.db_session.add(doctor)
        self.db_session.commit()
        fetched_doctor = self.doctor_service.get_doctor_by_uid(doctor.public_id)
        self.assertEqual(fetched_doctor.CRM, "12345")

    def test_get_doctor_by_uid_not_found(self):
        with self.assertRaises(HTTPException) as excinfo:
            self.doctor_service.get_doctor_by_uid(uuid.uuid4())
        self.assertEqual(excinfo.exception.status_code, 404)

    def test_get_doctor_by_crm_success(self):
        doctor = DoctorModel(CRM="12345", specialty=SpecialtyEnum.CARDIOLOGY, user_id=1)
        self.db_session.add(doctor)
        self.db_session.commit()
        fetched_doctor = self.doctor_service.get_doctor_by_crm("12345")
        self.assertEqual(fetched_doctor.CRM, "12345")

    def test_get_all_doctors(self):
        doctor1 = DoctorModel(CRM="1", specialty=SpecialtyEnum.CARDIOLOGY, user_id=1)
        doctor2 = DoctorModel(CRM="2", specialty=SpecialtyEnum.NEUROLOGY, user_id=2)
        self.db_session.add_all([doctor1, doctor2])
        self.db_session.commit()
        doctors = self.doctor_service.get_all_doctors()
        self.assertEqual(len(doctors), 2)

    def test_get_doctors_by_specialty(self):
        doctor1 = DoctorModel(CRM="1", specialty=SpecialtyEnum.CARDIOLOGY, user_id=1)
        doctor2 = DoctorModel(CRM="2", specialty=SpecialtyEnum.NEUROLOGY, user_id=2)
        self.db_session.add_all([doctor1, doctor2])
        self.db_session.commit()
        doctors = self.doctor_service.get_doctors_by_specialty(SpecialtyEnum.CARDIOLOGY)
        self.assertEqual(len(doctors), 1)
        self.assertEqual(doctors[0].CRM, "1")

    def test_update_doctor_success(self):
        doctor = DoctorModel(CRM="12345", specialty=SpecialtyEnum.CARDIOLOGY, user_id=1)
        self.db_session.add(doctor)
        self.db_session.commit()
        updated_doctor = self.doctor_service.update_doctor(
            doctor.public_id, {"CRM": "54321"}
        )
        self.assertEqual(updated_doctor.CRM, "54321")

    def test_update_doctor_invalid_specialty(self):
        doctor = DoctorModel(CRM="12345", specialty=SpecialtyEnum.CARDIOLOGY, user_id=1)
        self.db_session.add(doctor)
        self.db_session.commit()
        with self.assertRaises(HTTPException) as excinfo:
            self.doctor_service.update_doctor(doctor.public_id, {"specialty": 999})
        self.assertEqual(excinfo.exception.status_code, 400)

    def test_update_doctor_invalid_status(self):
        doctor = DoctorModel(CRM="12345", specialty=SpecialtyEnum.CARDIOLOGY, user_id=1)
        self.db_session.add(doctor)
        self.db_session.commit()
        with self.assertRaises(HTTPException) as excinfo:
            self.doctor_service.update_doctor(doctor.public_id, {"status": 999})
        self.assertEqual(excinfo.exception.status_code, 400)

    def test_delete_doctor(self):
        doctor = DoctorModel(CRM="12345", specialty=SpecialtyEnum.CARDIOLOGY, user_id=1)
        self.db_session.add(doctor)
        self.db_session.commit()
        doctor_uid = doctor.public_id
        self.doctor_service.delete_doctor(doctor_uid)
        with self.assertRaises(HTTPException):
            self.doctor_service.get_doctor_by_uid(doctor_uid)
