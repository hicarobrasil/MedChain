from fastapi import status

from app.models.doctor import DoctorModel, SpecialtyEnum
from app.models.user import UserModel, StatusEnum
from app.tests import AdminAPITestCase


class TestDoctorAPI(AdminAPITestCase):

    def test_list_doctors_success(self):
        user = UserModel(
            full_name="Doctor List",
            email="doc_list@test.com",
            password="hash",
            status=StatusEnum.ACTIVE,
        )
        self.db_session.add(user)
        self.db_session.commit()
        doctor = DoctorModel(
            user_id=user.id, CRM="123", specialty=SpecialtyEnum.GENERAL
        )
        self.db_session.add(doctor)
        self.db_session.commit()
        response = self.test_client.get("/api/v1/doctors/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.json()), 1)

    def test_get_doctor_success(self):
        user = UserModel(
            full_name="Doctor Get",
            email="doc_get@test.com",
            password="hash",
            status=StatusEnum.ACTIVE,
        )
        self.db_session.add(user)
        self.db_session.commit()
        doctor = DoctorModel(
            user_id=user.id, CRM="456", specialty=SpecialtyEnum.CARDIOLOGY
        )
        self.db_session.add(doctor)
        self.db_session.commit()
        response = self.test_client.get(f"/api/v1/doctors/{doctor.public_id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data["crm"], "456")
        self.assertEqual(data["specialty"], "CARDIOLOGY")

    def test_create_doctor_success(self):
        payload = {
            "CRM": "789",
            "specialty": "PEDIATRICS",
            "full_name": "Doctor Create",
            "email": "doc_create@test.com",
            "password": "senha123",
        }
        response = self.test_client.post("/api/v1/doctors/", json=payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.json()
        self.assertEqual(data["name"], "Doctor Create")
        self.assertEqual(data["crm"], "789")
        self.assertEqual(data["specialty"], "PEDIATRICS")

    def test_update_doctor_success(self):
        user = UserModel(
            full_name="Doctor Update",
            email="doc_update@test.com",
            password="hash",
            status=StatusEnum.ACTIVE,
        )
        self.db_session.add(user)
        self.db_session.commit()
        doctor = DoctorModel(
            user_id=user.id, CRM="321", specialty=SpecialtyEnum.GENERAL
        )
        self.db_session.add(doctor)
        self.db_session.commit()
        response = self.test_client.put(
            f"/api/v1/doctors/{doctor.public_id}/",
            json={
                "CRM": "654",
                "specialty": "NEUROLOGY",
                "full_name": "Doctor Atualizado",
                "email": "doc_update@test.com",
                "password": "senha123",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data["crm"], "654")
        self.assertEqual(data["specialty"], "NEUROLOGY")
        self.assertEqual(data["name"], "Doctor Atualizado")
