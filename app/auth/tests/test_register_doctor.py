from fastapi import status

from app.models.doctor import SpecialtyEnum
from app.tests import MedChainAPITestCase


class TestRegisterDoctor(MedChainAPITestCase):

    def test_register_doctor_duplicate_crm(self):
        from app.models.user import UserModel, StatusEnum
        from app.models.doctor import DoctorModel

        user = UserModel(
            full_name="Doctor Existing",
            email="exist@test.com",
            password="hash",
            status=StatusEnum.ACTIVE,
        )
        self.db_session.add(user)
        self.db_session.commit()
        doctor = DoctorModel(
            user_id=user.id, CRM="123456", specialty=SpecialtyEnum.GENERAL
        )
        self.db_session.add(doctor)
        self.db_session.commit()
        payload = {
            "email": "new@test.com",
            "password": "password123",
            "CRM": "123456",
            "specialty": SpecialtyEnum.GENERAL.value,
            "full_name": "Doctor New",
        }
        response = self.test_client.post("/api/v1/auth/register-doctor", json=payload)
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(
            response.json()["detail"], "Este CRM já está cadastrado para outro médico."
        )
