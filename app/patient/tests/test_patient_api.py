from uuid import uuid4
from unittest.mock import patch

from fastapi import status
from sqlalchemy.exc import IntegrityError

from app.auth import AuthenticatedUser, get_user
from app.main import app
from app.medical_record.tests.factories import create_doctor_and_patient
from app.models.patient import PatientModel
from app.patient.tests.factories import patient_payload
from app.tests import AdminAPITestCase


class TestPatientRecordAPI(AdminAPITestCase):
    def setUp(self):
        super().setUp()
        self.url = "/api/v1/patients/"
        self.data = patient_payload()

    def test_create_patient_success(self):
        response = self.test_client.post(self.url, json=self.data)
        self.assertEqual(response.status_code, 200)
        patient = self.db_session.query(PatientModel).one()
        self.assertEqual(response.json()["patient_public_id"], str(patient.public_id))
        self.assertEqual(patient.user.email, self.data["email"])

    def test_registration_links_doctor(self):
        doctor, _ = create_doctor_and_patient(self.db_session)
        user = AuthenticatedUser(
            doctor.user.email, {"profile_role_group_active": "doctor"}
        )
        app.dependency_overrides[get_user] = lambda: user
        result = self.test_client.post(self.url, json=self.data)
        self.assertEqual(result.status_code, 200)
        patients = self.test_client.get(self.url).json()
        self.assertEqual([p["email"] for p in patients], [self.data["email"]])

    def test_unique_email_and_phone(self):
        self.assertEqual(
            self.test_client.post(self.url, json=self.data).status_code, 200
        )
        for change in ({"phone": "555555"}, {"email": "other@example.org"}):
            with self.subTest(change=change):
                response = self.test_client.post(self.url, json={**self.data, **change})
                self.assertEqual(response.status_code, 409)
        self.assertEqual(self.db_session.query(PatientModel).count(), 1)

    def test_constraint_failure(self):
        for field, message in (
            ("email", "E-mail"),
            ("cellphone", "Telefone"),
            ("other", "Dados duplicados"),
        ):
            with self.subTest(field=field), patch.object(
                self.db_session,
                "commit",
                side_effect=IntegrityError("", {}, Exception(field)),
            ):
                response = self.test_client.post(self.url, json=self.data)
                self.assertEqual(response.status_code, 409)
                self.assertIn(message, response.json()["detail"])
                self.assertEqual(self.db_session.query(PatientModel).count(), 0)

    def test_update_missing_patient(self):
        self.assertEqual(
            self.test_client.put(
                self.url + str(uuid4()) + "/", data={"name": "X"}
            ).status_code,
            404,
        )

    def test_get_patient_by_uid_success(self):
        from app.models.user import UserModel, StatusEnum
        from app.models.patient import PatientModel, GenderEnum
        from datetime import date

        user = UserModel(
            full_name="Test Patient",
            email="testget@test.com",
            password="hash",
            status=StatusEnum.ACTIVE,
        )
        self.db_session.add(user)
        self.db_session.commit()
        patient = PatientModel(
            cellphone="123456",
            birth_date=date(1990, 1, 1),
            gender=GenderEnum.MALE,
            user_id=user.id,
        )
        self.db_session.add(patient)
        self.db_session.commit()
        response = self.test_client.get(f"/api/v1/patients/{user.public_id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["name"], "Test Patient")
        self.assertEqual(response.json()["cellphone"], "123456")

    def test_update_patient_success(self):
        from app.models.user import UserModel, StatusEnum
        from app.models.patient import PatientModel, GenderEnum
        from datetime import date

        user = UserModel(
            full_name="Test Patient",
            email="testupdate@test.com",
            password="hash",
            status=StatusEnum.ACTIVE,
        )
        self.db_session.add(user)
        self.db_session.commit()
        patient = PatientModel(
            cellphone="123456",
            birth_date=date(1990, 1, 1),
            gender=GenderEnum.MALE,
            user_id=user.id,
        )
        self.db_session.add(patient)
        self.db_session.commit()
        update_data = {
            "name": "Updated Name",
            "phone": "654321",
            "email": "updated@example.org",
            "gender": 1,
        }
        response = self.test_client.put(
            f"/api/v1/patients/{user.public_id}/", data=update_data
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["message"], "Paciente atualizado com sucesso")
        self.db_session.refresh(user)
        self.db_session.refresh(patient)
        self.assertEqual(user.full_name, "Updated Name")
        self.assertEqual(patient.cellphone, "654321")
        self.assertEqual(user.email, "updated@example.org")
        self.assertEqual(patient.gender, GenderEnum.FEMALE)
